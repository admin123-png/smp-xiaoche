#!/usr/bin/env python3                                  # 使用python3作为解释脚本
# -X- coding: utf-8 -X-                                 # 声明使用utf-8编码

import RPi.GPIO as GPIO                                 # 导入树莓派GPIO引脚控制接口
import time                                             # 导入时间控制功能

# 引脚定义
PWMA = 18                                               # 左电机PWM控制引脚(BCM编号)    
AIN1 = 22                                               # 左电机方向控制1
AIN2 = 27                                               # 左电机方向控制2

PWMB = 23                                               # 右电机PWM控制引脚(BCM编号)
BIN1 = 25                                               # 右电机方向控制1
BIN2 = 24                                               # 右电机方向控制2

# 全局变量（PWM对象）
L_Motor = None                                          # 左电机PWM对象占位符
R_Motor = None                                          # 右电机PWM对象占位符


def setup():
    GPIO.setwarnings(False)                             # 关闭GPIO警告，避免干扰
    GPIO.setmode(GPIO.BCM)                              # 使用BCM编号模式（物理引脚2-27）

    # 设置所有引脚为输出
    GPIO.setup(AIN2, GPIO.OUT)
    GPIO.setup(AIN1, GPIO.OUT)
    GPIO.setup(PWMA, GPIO.OUT)
    GPIO.setup(BIN1, GPIO.OUT)
    GPIO.setup(BIN2, GPIO.OUT)
    GPIO.setup(PWMB, GPIO.OUT)

    # 初始化PWM对象（100Hz频率），start(0)表示初始占空比0%
    global L_Motor, R_Motor
    L_Motor = GPIO.PWM(PWMA, 100)
    L_Motor.start(0)
    R_Motor = GPIO.PWM(PWMB, 100)
    R_Motor.start(0)

                                                        #前进函数
def Motorforward(speed, sleeptime): 
    print("Forward")                                    # 日志输出
    # 左电机：正转（AIN1高电平，AIN2低电平）
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN1, True)
    GPIO.output(AIN2, False)

    # 右电机：正转（BIN1高电平，BIN2低电平）
    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN1, True)  
    GPIO.output(BIN2, False) 
    time.sleep(sleeptime)                               # 保持动作指定时间

                                                        #后退函数
def Car_back(speed, sleeptime):
    print("Back")
    # 左电机：反转（AIN1低电平，AIN2高电平）
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN1, False) 
    GPIO.output(AIN2, True)

    # 右电机：反转（BIN1低电平，BIN2高电平）
    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN1, False) 
    GPIO.output(BIN2, True)
    time.sleep(sleeptime)

                                                        #左转函数
def trunleft(speed, sleeptime):
    print("Left")
    # 左电机：停止（占空比0%）
    L_Motor.ChangeDutyCycle(0)
    GPIO.output(AIN1, False)
    GPIO.output(AIN2, False)

    # 右电机：正转（驱动小车绕左轮轴心右转）
    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN1, True)
    GPIO.output(BIN2, False)
    time.sleep(sleeptime)

                                                        #右转函数
def trunright(speed, sleeptime):
    print("Right")
    # 左电机：正转（驱动小车绕右轮轴心左转）
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN1, True)
    GPIO.output(AIN2, False)

    # 右电机：停止（占空比0%）
    R_Motor.ChangeDutyCycle(0)
    GPIO.output(BIN1, False)
    GPIO.output(BIN2, False)
    time.sleep(sleeptime)

                                                        #停止函数
def Car_stop(sleeptime):
    print("Stop")
    # 双电机完全停止（占空比0%）
    L_Motor.ChangeDutyCycle(0)
    R_Motor.ChangeDutyCycle(0)
    time.sleep(sleeptime)

                                                        #主程序
if __name__ == '__main__':
    setup()                                             # 初始化硬件                        
    try:
        while True:
            Motorforward(50, 2)                         # 50%速度前进2秒
            Car_back(50, 2)                             # 50%速度后退2秒
            trunleft(50, 1)                             # 50%速度左转2秒
            trunright(50, 1)                            # 50%速度右转2秒
            Car_stop(1)                                 # 停止一秒
    except KeyboardInterrupt:                           #确保用户可随时通过Ctrl+C安全终止程序
        GPIO.cleanup()                                  # 清理GPIO资源，防止下次运行出错