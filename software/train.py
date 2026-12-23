"""trains the policy drive.py runs. a thousand simulated Rias get random keys, and learn to do what the keys say.
progress shows in the metrics tab, and SAVE is updated every few minutes."""
import copy, json, gymnasium, mujoco, torch, numpy as np
from joblib import cpu_count
from mujoco.rollout import Rollout
from scipy.spatial.transform import Rotation
from stable_baselines3 import PPO
from stable_baselines3.common.utils import LinearSchedule
from stable_baselines3.common.vec_env import VecEnv, VecNormalize
from botblocks import MujocoEnv, Plane, Policy, get, save_policy
from botblocks.rl.metrics import HostMetrics
from botblocks.wire import api
from ria import Ria, SPEED, TURN, LAUNCH, AIR

START = None                # a policy to keep improving, like '~/ria/pi', or None to learn from nothing
SAVE = '~/ria/pi-new'       # rename it to ~/ria/pi once it drives well
STEPS = 100_000_000
DT, TIMESTEP, SECONDS = .01, .002, 10
FALL, JUMP = (20, 80), (25, 2)            # what a fall costs and a fast launch earns, at first and from halfway on: too careful too early and it never dares to jump
MASS = dict(head=.284, upper_leg=.141, lower_leg=.031, wheel=.046)    # kg, from the readme: 150 g motors a side, 200 plastic, 150 battery, 70 the rest
ROTOR = 2e-3                # kg m^2, the knee motor's rotor felt through its 10:1 gears. from the size of the RCTimer 5010's bell, 1.6e-3 to 2.4e-3
STAND, SQUAT, WHEEL = .16, .085, .0335    # head height above the wheels, and wheel radius, in m
PARTS = ['neck_l', 'neck_r', 'knee_l', 'knee_r', 'wheel_l', 'wheel_r']
LIMIT = np.array([1.5708] * 2 + [1.] * 4)
near = lambda error, width: np.exp(-(error / width) ** 2)

def rewards(s):
    """s has one row per robot. each term is one thing we want"""
    speed_err, turn_err = s.speed - s.command[:, 0], s.turn - s.command[:, 1]
    held, air = s.held, ~s.held & (s.since < AIR)
    launch, flying = air & (s.since < LAUNCH), air & (s.clear > .004)
    height_err = s.height - np.where(held, SQUAT, STAND)
    return dict(
        alive=1,
        speed=1.2 * near(speed_err, .5) + .8 * near(speed_err, .12) - abs(speed_err) + .5 * near(speed_err, .03) * (s.command[:, 0] == 0),
        turn=.6 * near(turn_err, 1.5) + .5 * near(turn_err, .35) - .5 * abs(turn_err) - 1.5 * np.minimum(abs(turn_err), .5) * (s.command[:, 1] == 0),
        height=np.where(launch | flying, 0, near(height_err, .02) - 15 * abs(height_err)),
        jump=s.jump_pay * launch * np.clip(s.rise, 0, 2.8) ** 2 + np.where(air, 40 * np.minimum(s.clear, .3), -8 * np.clip(s.wheels.max(1) - WHEEL - .004, 0, .1)),
        level=-4 * (1 - s.up ** 2),
        smooth=-.03 * (s.ang_vel[:, :2] ** 2).sum(1) - .25 * (s.action - s.last) ** 2 @ [.3, .3, 1, 1, 1, 1] - .03 * (s.action[:, 2:] ** 2).sum(1),
        legs=-.4 * ((s.q[:, 0] + s.q[:, 1]) ** 2 + (s.q[:, 2] + s.q[:, 3]) ** 2) - 8 * np.maximum(0, .05 - s.knees.min(1)))

def fell(s): return (s.up < .6) | (s.pos[:, 2] < .06) | (s.knees.min(1) < .028)

class Rias(VecEnv):
    """steps every robot at once in MuJoCo. observations are the ones Policy gives the real thing"""
    def __init__(self, n=1024, variants=32):
        self.rng = np.random.default_rng()
        ria = Ria()
        self.bots = [copy.deepcopy(ria) for _ in range(n)]
        for i, bot in enumerate(self.bots): bot['imu_head'].vel = lambda i=i: (0, self.speed[i], 0)
        mjcf = json.loads(get(api('robot', ria.path) + '.mjcf.json'))
        self.models = [self.model(mjcf, varied=i > 0) for i in range(variants)]
        path = {name.rsplit('/', 1)[-1]: joint for name, joint in mjcf['joints'].items()}
        links = ['upper_leg_l', 'upper_leg_r', 'lower_leg_l', 'lower_leg_r', 'wheel_l', 'wheel_r']
        self.joints = np.array([self.models[0].joint(path[link]).qposadr[0] for link in links])
        self.sim = Rollout(nthread=cpu_count())
        self.datas = [mujoco.MjData(self.models[0]) for _ in range(cpu_count())]
        self.starts = np.array([self.start(i) for i in range(3000)])
        self.per_robot = [self.models[i % variants] for i in range(n)]
        super().__init__(n, gymnasium.spaces.Box(-np.inf, np.inf, (39,), np.float32), gymnasium.spaces.Box(np.float32(-LIMIT), np.float32(LIMIT)))

    def model(self, mjcf, varied):
        spec = mujoco.MjSpec.from_string(mjcf['xml'].replace('<worldbody>', '<worldbody><geom type="plane" size="1 1 .1"/>', 1))
        for part in ('lower_leg_l', 'lower_leg_r', 'wheel_l', 'wheel_r'):
            site = next(site for body, site in mjcf['bodies'].items() if body.endswith(part))
            spec.add_sensor(type=mujoco.mjtSensor.mjSENS_FRAMEPOS, objtype=mujoco.mjtObj.mjOBJ_SITE, objname=site)
        spec.option.timestep = TIMESTEP
        model = spec.compile()
        r, link = self.rng, lambda name: [model.site(site).bodyid[0] for body, site in mjcf['bodies'].items() if body.rsplit('/', 1)[-1].removesuffix('_l').removesuffix('_r') == name]
        real = 1 if not varied else r.choice([1, 0, r.random()], p=[.5, .35, .15])    # 0 is the weights in the robot file, which botblocks simulates
        for name, mass in MASS.items():
            for body in link(name):
                scale = (mass / model.body_mass[body]) ** real * (r.uniform(.9, 1.1) if varied else 1)
                model.body_mass[body] *= scale; model.body_inertia[body] *= scale
        model.body_ipos[link('upper_leg'), 1:] *= 1 - .64 * real          # the knee motor sits at the hip
        model.dof_armature[[model.joint(j).dofadr[0] for path, j in mjcf['joints'].items() if path[:-2].endswith('lower_leg')]] = ROTOR * real
        if varied:    # no two robots or floors are the same
            model.geom_friction[:, 0] = r.uniform(.4, 1)
            model.body_ipos[1, 2] += r.uniform(-.01, .01)                 # nobody has measured how high the head's weight sits
            model.dof_armature[:] *= r.uniform(.2, 1.3)
            model.actuator_gear[2:, 0] *= r.uniform(.85, 1.1); model.actuator_forcerange[:2] *= r.uniform(.85, 1.1)
            model.actuator_biasprm[:2, 2] *= r.uniform(.7, 3.5)            # how much the neck servos damp themselves is not known
        return model

    def start(self, i):
        """standing still, or thrown in with bent legs, tilted, moving, sometimes in the air"""
        m, r = self.models[0], self.rng
        d = mujoco.MjData(m)
        if i % 4:
            bend = r.uniform(-.45, .5)
            d.qpos[self.joints[:4]] = bend * np.array([-1, 1, 2, -2]) + r.normal(0, .05, 4)
            mujoco.mju_euler2Quat(d.qpos[3:7], np.array([r.uniform(-np.pi, np.pi), *r.normal(0, .12, 2)]), 'zxy')
            d.qvel[:] = r.normal(0, [.4, .6, .2, .7, .7, .7] + [.5] * 6)
        mujoco.mj_forward(m, d)
        d.qpos[2] += WHEEL + .001 - d.sensordata.reshape(4, 3)[2:, 2].min() + (r.uniform(0, .22) if r.random() < .2 else 0)
        state = np.zeros(mujoco.mj_stateSize(m, mujoco.mjtState.mjSTATE_FULLPHYSICS))
        mujoco.mj_getState(m, d, state, mujoco.mjtState.mjSTATE_FULLPHYSICS)
        return state

    def reset(self):
        n = self.num_envs
        self.state, self.pos, self.vel, self.accel, self.ang_vel = np.zeros((n, self.starts.shape[1])), *np.zeros((4, n, 3))
        self.command, self.last, self.want, self.space = np.zeros((n, 3)), np.zeros((n, 6)), np.zeros((n, 2)), np.zeros(n, bool)
        self.t, self.peak, self.speed, self.log = np.zeros(n, int), np.zeros(n), np.zeros(n), {}
        self.restart(range(n))
        return self.observe()

    def restart(self, robots):
        for i in robots:
            self.state[i] = self.starts[self.rng.integers(len(self.starts))]
            self.bots[i].reset()
            for x in (self.vel, self.accel, self.ang_vel, self.command, self.last, self.want, self.space, self.t, self.peak, self.speed): x[i] = 0
        self.pos = self.state[:, 1:4].copy()
        self.body = Rotation.from_quat(self.state[:, 4:8], scalar_first=True)
        self.held, self.since = np.array([bot.held for bot in self.bots]), np.array([bot.since for bot in self.bots])

    def press_keys(self):
        """each robot's keys change about once a second, and go through the same Ria.input as real ones"""
        r, n = self.rng, self.num_envs
        kind, change = r.random((n, 2)), r.random(n) < .012
        want = np.where(kind < .35, 0, np.where(kind < .85, r.choice([-1, 1], (n, 2)), r.uniform(-1.1, 1.1, (n, 2))))
        self.want[change] = want[change]
        self.space ^= r.random(n) < .015
        for bot, drive, space in zip(self.bots, self.want.tolist(), self.space.tolist()): bot.input(*drive, space)
        self.command = np.array([bot['command'].obs for bot in self.bots])
        self.held, self.since = np.array([bot.held for bot in self.bots]), np.array([bot.since for bot in self.bots])

    def observe(self):
        self.q, qvel = self.state[:, 1 + self.joints], self.state[:, 13 + self.joints]
        joints = np.stack([np.sin(self.q), np.cos(self.q), qvel], 2).reshape(-1, 18)
        body = lambda v: self.body.apply(v, inverse=True)
        gravity = body(np.tile([0., 0, -1], (self.num_envs, 1)))
        return np.hstack([gravity, self.ang_vel, body(self.vel), body(self.accel), joints, self.command, self.last]).astype(np.float32)

    def step_async(self, action): self.action = np.clip(action, -LIMIT, LIMIT).astype(float)

    def step_wait(self):
        shoved = self.rng.random(self.num_envs) < .004
        self.state[shoved, 14:20] += self.rng.normal(0, [.5, .5, .2, 1, 1, 1], (shoved.sum(), 6))
        controls = np.repeat(self.action[:, None], round(DT / TIMESTEP), 1)
        states, sensors = self.sim.rollout(self.per_robot, self.datas, self.state, controls)
        self.state, heights = states[:, -1].copy(), sensors[:, -1].reshape(-1, 4, 3)[:, :, 2]
        broken = ~np.isfinite(self.state).all(1)
        self.state[broken] = self.starts[0]

        # velocities from differences between ticks, like botblocks' imu
        body, pos = Rotation.from_quat(self.state[:, 4:8], scalar_first=True), self.state[:, 1:4].copy()
        vel = (pos - self.pos) / DT
        self.accel, self.ang_vel = (vel - self.vel) / DT, (self.body.inv() * body).as_rotvec() / DT
        self.pos, self.vel, self.body = pos, vel, body
        self.speed, self.turn, self.rise, self.up = body.apply(vel, inverse=True)[:, 1], self.ang_vel[:, 2], vel[:, 2], body.as_matrix()[:, 2, 2]
        self.knees, self.wheels, self.q = heights[:, :2], heights[:, 2:], self.state[:, 1 + self.joints]
        self.height, self.clear = pos[:, 2] - self.wheels.mean(1), np.maximum(0, self.wheels.min(1) - WHEEL - .001)

        reward, fall = sum(rewards(self).values()) * .1, fell(self) | broken
        reward -= self.fall_cost * fall
        self.t += 1
        self.peak = np.where(self.since == 0, 0, np.maximum(self.peak, self.clear))
        driving = (self.t > 100) & ~self.held & (self.since > AIR + 20)
        for name, values in {
            'falls per min': fall * 60 / DT, 'jump height': self.peak[~self.held & (self.since == AIR - 1)], 'squat height': self.height[self.held],
            'speed error': abs(self.speed - self.command[:, 0])[driving], 'turn error': abs(self.turn - self.command[:, 1])[driving],
        }.items(): self.log.setdefault(name, []).extend(values)

        self.last = self.action
        self.press_keys()
        obs, late = self.observe(), self.t >= SECONDS / DT
        done, infos = fall | late, [{} for _ in self.bots]
        for i in np.flatnonzero(done): infos[i] = {'terminal_observation': obs[i], 'TimeLimit.truncated': bool(late[i] and not fall[i])}
        if done.any():
            self.last = self.last.copy()
            self.restart(np.flatnonzero(done))
            obs = self.observe()
        return obs, reward.astype(np.float32), done, infos

    # stable-baselines3 asks for these
    def close(self): self.sim.close()
    def get_attr(self, name, indices=None): return [getattr(self, name, None)] * self.num_envs
    def set_attr(self, name, value, indices=None): setattr(self, name, value)
    def env_method(self, *a, **k): return [None] * self.num_envs
    def env_is_wrapped(self, *a, **k): return [False] * self.num_envs

class Progress(HostMetrics):
    def _on_rollout_start(self): 
        rias.fall_cost, rias.jump_pay = (x[1] if START else np.interp(self.num_timesteps, [0, STEPS / 2], x) for x in (FALL, JUMP))

    def _on_rollout_end(self):
        for name, values in rias.log.items(): self.logger.record(name, float(np.mean(values)) if len(values) else 0.)
        rias.log = {}
        if self.n_calls % (48 * 60) == 0: save_policy(self.model, SAVE)

MujocoEnv([Plane(), Ria()]).start(wait=False, loop=False)    # a workspace opens once there is something to show
torch.set_num_threads(cpu_count())
rias = Rias()
settings = dict(n_steps=48, batch_size=8192, n_epochs=5, gamma=.995, learning_rate=LinearSchedule(4e-4, 4e-5, 1), ent_coef=.002, target_kl=.03, device='cpu', verbose=1)
if START: model = Policy(START, env=rias, **settings).pi
else: model = PPO('MlpPolicy', VecNormalize(rias, gamma=.995), policy_kwargs=dict(net_arch=[256, 128], activation_fn=torch.nn.ELU, log_std_init=-1.5), **settings)
model.botblocks_spec = dict(robot=rias.bots[0].path, subsys=['imu_head', *PARTS, 'command'], dt=DT, timestep=TIMESTEP)
model.learn(STEPS, callback=Progress(), log_interval=5)
save_policy(model, SAVE)
