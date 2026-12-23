from botblocks import Robot, Command

SPEED, TURN = 2.5, 6.    # m/s, rad/s
ACCEL = .04              # m/s per tick: speed changes are eased in at 4 m/s^2
GRIP = 3.                # m/s^2 sideways: turning eases off with speed so it doesn't tip over
SQUAT, LAUNCH, AIR = 15, 25, 55    # ticks (10 ms): shortest squat; told to jump after release; commands held still after release

class Ria(Robot):
    def __init__(self):
        super().__init__('/users/b4/ria/robot')
        self['command'] = Command(n = 3)
        self.fwd, self.held, self.down, self.since = 0, False, 0, AIR

    def spec(self):
        return {**super().spec(), 'cls': 'Robot'}

    def reset(self):
        super().reset()
        self.fwd, self.held, self.down, self.since = 0, False, 0, AIR
        self['command'].set([0, 0, 0])

    def input(self, fwd: float, turn: float, jump: bool):
        """fwd and turn from -1 to 1. squats while jump is true, jumps when it goes false. call once per tick"""
        # a press in the air waits for the landing, and a tap still squats long enough to stop turning
        held = jump and (self.held or self.since + 1 >= AIR) or self.held and self.down < SQUAT
        self.since = 0 if self.held and not held else self.since + 1
        self.held, self.down = held, self.down + 1 if held else 0
        if self.since >= AIR:
            self.fwd += max(-ACCEL, min(ACCEL, fwd * SPEED - self.fwd))
            limit = min(TURN, GRIP / max(abs(self['imu_head'].vel()[1]), .1))
            turn = max(-limit, min(limit, turn * TURN))
        else: turn = 0
        self['command'].set([self.fwd, turn, 1 if held else -1 if self.since < LAUNCH else 0])

    def state(self, wheel_zone = 0.04, fall_angle = 0.7):
        U = self['imu_head']
        pos = U.pos()
        head = pos[2]
        upright = -U.gravity()[2]
        lowest = min(self['wheel_l'].pose.pos[2], self['wheel_r'].pose.pos[2])
        ground = max(self['wheel_l'].pose.pos[2], self['wheel_r'].pose.pos[2]) < wheel_zone
        legs = U.to_body([self[name].pose.pos - pos for name in ('wheel_l', 'wheel_r', 'neck_l', 'neck_r')])
        splay = max(abs(legs[0, 1] + legs[1, 1]), abs(legs[2, 1] + legs[3, 1]))
        knee = min(self['knee_l'].pose.pos[2], self['knee_r'].pose.pos[2]) < lowest
        fall = upright < fall_angle or head - lowest < wheel_zone
        rise = (U.vel_world()[2] + min(self['imu_wheel_l'].vel_world()[2], self['imu_wheel_r'].vel_world()[2])) / 2
      
        return {
            'height': head - lowest,
            'lowest': lowest,
            'speed': U.vel()[1],
            'turn': U.ang_vel()[2],
            'upright': -U.gravity()[2],
            'ground': ground,
            'knee': knee,
            'splay': splay,
            'rise': rise,
            'fall': fall
        }
