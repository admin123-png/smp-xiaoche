from aip import AipSpeech                                                             # 导入百度AI语音合成服务接口
import pygame                                                                         # 用于音频播放
import RPi.GPIO as GPIO                                                               # 控制树莓派GPIO引脚
import time                                                                           # 提供延时和时间控制
import os                                                                             # 处理文件路径和系统操作

# 百度AI语音配置
App_ID = '122868330'
API_KEY = 'PqAUctu7P9bKX8rrI66ukKZ5'
SECRET_KEY = 'tTS41s6BONnqsZ4inn3V8WL7htRk30BG'
aipSpeech = AipSpeech(App_ID, API_KEY, SECRET_KEY)

# 树莓派引脚定义
PWMA = 18                                                                             # 电机PWM控制引脚
AIN1 = 22                                                                             # 电机方向控制引脚
AIN2 = 27
PWMB = 23
BIN1 = 25
BIN2 = 24
BtnPin = 19                                                                           # 启动按钮输入引脚
Gpin = 5                                                                              # LED指示灯引脚
Rpin = 6

# 语音播报函数
def robot_speech(content):
    print(f"正在合成语音: {content}")                                                  # 在终端打印状态，方便调试
    result = aipSpeech.synthesis(text=content, options={'spd': 2, 'vol': 5, 'per': 0})# 调用百度API将文本合成为语音
    
    # 保存语音文件
    if not isinstance(result, dict):
        with open('voice.mp3', 'wb') as f:
            f.write(result)
        
        # 播放语音
        pygame.mixer.init()
        # 确保路径正确，这里假设脚本和voice.mp3在同一目录，或者使用绝对路径
        music_path = '/home/pi/CLBROBOT/voice.mp3' 
        
        # 如果文件在当前目录生成，尝试读取当前目录的文件
        if os.path.exists('voice.mp3'):
            music_path = 'voice.mp3'
            
        pygame.mixer.music.load(music_path)
        pygame.mixer.music.play()
        
        # 等待语音播放完毕再继续，防止动作比语音快
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
    else:
        print("语音合成错误:", result)

# 小车运动函数
def Moveforward(speed, sleeptime):                                                    # 前进
    content = '小车前进'
    robot_speech(content)                                                             # 播放"小车前进"语音提示
    L_Motor.ChangeDutyCycle(speed)                                                    # 速度
    GPIO.output(AIN2, False)                                                          # 方向
    GPIO.output(AIN1, True)
    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN2, False)
    GPIO.output(BIN1, True)
    time.sleep(sleeptime)                                                             # 延迟

def Car_stop(sleeptime):                                                              # 停止
    content = '小车停止'
    robot_speech(content)
    L_Motor.ChangeDutyCycle(0)
    GPIO.output(AIN2, False)
    GPIO.output(AIN1, False)
    R_Motor.ChangeDutyCycle(0)
    GPIO.output(BIN2, False)
    GPIO.output(BIN1, False)
    time.sleep(sleeptime)

def Car_back(speed, sleeptime):                                                       # 后退
    content = '小车后退'
    robot_speech(content)
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN2, True)
    GPIO.output(AIN1, False)
    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN2, True)
    GPIO.output(BIN1, False)
    time.sleep(sleeptime)

def turnleft(speed, sleeptime):                                                       # 左转
    content = '小车左转'
    robot_speech(content)
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN2, True)
    GPIO.output(AIN1, False)
    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN2, False)
    GPIO.output(BIN1, True)
    time.sleep(sleeptime)

def turnright(speed, sleeptime):                                                      # 右转
    content = '小车右转'
    robot_speech(content)
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN2, False)
    GPIO.output(AIN1, True)
    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN2, True)
    GPIO.output(BIN1, False)
    time.sleep(sleeptime)

# 按键扫描函数
def keysacn():
    print("程序已启动，请按下连接在GPIO19的物理按钮开始运行...")
    val = GPIO.input(BtnPin)                                                          # 读取一次按钮引脚（GPIO19）的当前状态。
    while GPIO.input(BtnPin) == False:                                                # “复位”状态，确保程序是从“松开”的状态开始等待下一次按下
        val = GPIO.input(BtnPin)                                    
    while GPIO.input(BtnPin) == True:                                                 # 等待触发
        time.sleep(0.01)                                                              # 延时10毫秒
        val = GPIO.input(BtnPin)                                                      # 在循环中不断刷新 val 的值
    if val == True:                                                                   # 如果因为某种干扰跳出了循环但 val 还是高电平，它会点亮绿灯
        GPIO.output(Rpin, 1)
        while GPIO.input(BtnPin) == False:
            GPIO.output(Rpin, 0)
    else:                                                                             # 检测到按钮按下，红灯亮（假设低电平点亮）或灭（假设高电平点亮，具体看电路连接）,已触发
        GPIO.output(Rpin, 0)

# 主程序初始化
GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)                                                                # 设置GPIO模式为BCM编号
GPIO.setup(Gpin, GPIO.OUT)                                                            # 配置各引脚为输入或输出模式
GPIO.setup(Rpin, GPIO.OUT)
GPIO.setup(BtnPin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(AIN2, GPIO.OUT)
GPIO.setup(AIN1, GPIO.OUT)
GPIO.setup(PWMA, GPIO.OUT)
GPIO.setup(BIN1, GPIO.OUT)
GPIO.setup(BIN2, GPIO.OUT)
GPIO.setup(PWMB, GPIO.OUT)

L_Motor = GPIO.PWM(PWMA, 100)                                                         # 设置PWM频率为100Hz
L_Motor.start(0)                                                                      # 启动PWM并初始化占空比为0
R_Motor = GPIO.PWM(PWMB, 100)
R_Motor.start(0)

#主程序逻辑
try:
    # 1. 等待物理按钮按下
    keysacn()
    
    # 2. 开始演示流程
    content = '下面运行创乐博AI智能小车演示程序'
    robot_speech(content)
    time.sleep(1) # 等待语音稍微缓冲一下
    
    Moveforward(50, 3)
    Car_back(50, 3)
    turnleft(50, 3)
    turnright(50, 3)
    Car_stop(3)
    
except KeyboardInterrupt:
    print("程序被用户终止")
finally:
    # 清理资源
    L_Motor.stop()
    R_Motor.stop()
    GPIO.cleanup()
    print("GPIO已清理，程序结束")