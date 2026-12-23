from botblocks import Plane, Policy, Keyboard, MujocoEnv
from ria import Ria

robot, keys = Ria(), Keyboard()

@robot.loop
def _(bot, env):
    bot.input(('w' in keys) - ('s' in keys), ('a' in keys) - ('d' in keys), ' ' in keys)


MujocoEnv([Plane(size=8), robot, keys]).run(Policy('~/ria/pi', robot=robot))
