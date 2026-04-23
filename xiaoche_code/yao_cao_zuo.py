#!/usr/bin/env python3                                      # 使用python3作为解释脚本
# -*- coding: utf-8 -*-                                     # 使用utf-8编码

import os                                                   # 执行系统命令(蓝牙连接)
import time                                                 # 提供时间控制功能
import RPi.GPIO as GPIO                                     # 导入树莓派GPIO引脚控制接口
os.environ["SDL_VIDEODRIVER"] = "dummy"                     # 必须在导入 pygame 之前设置这个环境变量，这样即使树莓派没有接显示器程序也不会报错
import pygame                                               # 导入 pygame

# ==========================================
# 1. 蓝牙连接功能 (指定地址直连)
# ==========================================
def connect_bluetooth_controller():                         # 定义蓝牙手柄连接函数
    target_mac = "20:25:12:31:2A:48"                        # 指定目标手柄的MAC地址

    print(f"--------------------------------")              # 输出连接提示信息，指导用户操作
    print(f"正在尝试连接手柄: {target_mac}")
    print(f"请确保手柄已开机 (灯条闪烁)")
    print(f"--------------------------------")

                                                            # 执行蓝牙连接指令
                                                            # pair: 配对 (如果之前配对过会很快)
                                                            # trust: 信任 (防止下次需要重新配对)
                                                            # connect: 连接
    cmd = f"echo -e 'pair {target_mac}\\ntrust {target_mac}\\nconnect {target_mac}\\nquit' | bluetoothctl"
    os.system(cmd)

    print("连接指令已发送。")
    time.sleep(2)                                           # 给蓝牙一点时间建立连接

# ==========================================
# 2. GPIO 设置
# ==========================================
PWMA = 18                                                   # 左电机PWM控制引脚(BCM编号)
AIN1 = 22                                                   # 左电机方向控制1
AIN2 = 27                                                   # 左电机方向控制2

PWMB = 23                                                   # 右电机PWM控制引脚(BCM编号)
BIN1 = 25                                                   # 右电机方向控制1
BIN2 = 24                                                   # 右电机方向控制2

GPIO.setwarnings(False)                                     # 关闭GPIO警告信息
GPIO.setmode(GPIO.BCM)                                      # 使用BCM引脚编号模式（物理引脚2-27）

GPIO.setup(AIN1, GPIO.OUT)                                  # 设置所有相关引脚为输出模式，准备控制电机
GPIO.setup(AIN2, GPIO.OUT)
GPIO.setup(PWMA, GPIO.OUT)
GPIO.setup(BIN1, GPIO.OUT)
GPIO.setup(BIN2, GPIO.OUT)
GPIO.setup(PWMB, GPIO.OUT)


L_Motor = GPIO.PWM(PWMA, 100)                               # 创建PWM对象，频率100Hz
R_Motor = GPIO.PWM(PWMB, 100)
L_Motor.start(0)                                            #启动PWM，初始占空比0%（电机静止）
R_Motor.start(0)

# ==========================================
# 3. 小车运动函数
# ==========================================
def Moveforward(speed, sleeptime):                          # 控制小车前进
    L_Motor.ChangeDutyCycle(speed)                          # 设置左电机速度（0-100%）
    GPIO.output(AIN2, False)                                #  输出低电平
    GPIO.output(AIN1, True)                                 #  输出高电平

    R_Motor.ChangeDutyCycle(speed)                          # 设置左电机速度（0-100%）
    GPIO.output(BIN2, False)                                # 输出低电平
    GPIO.output(BIN1, True)                                 # 输出高电平
    time.sleep(sleeptime)                                   # 保持动作指定时间

def Car_back(speed, sleeptime):                             # 控制小车后退(反转)
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN2, True)
    GPIO.output(AIN1, False)

    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN2, True)
    GPIO.output(BIN1, False)
    time.sleep(sleeptime)

def turnleft(speed, sleeptime):                             # 控制小车左转(左电机反转,右电机正转)
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN2, True)
    GPIO.output(AIN1, False)

    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN2, False)
    GPIO.output(BIN1, True)
    time.sleep(sleeptime)

def turnright(speed, sleeptime):                            # 控制小车右转(左电机正转,右电机反转)
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN2, False)
    GPIO.output(AIN1, True)

    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN2, True)
    GPIO.output(BIN1, False)
    time.sleep(sleeptime)

def Car_stop(sleeptime):                                    # 控制小车停止(方向引脚全部设为低电平，确保电机静止)
    L_Motor.ChangeDutyCycle(0)
    GPIO.output(AIN2, False)
    GPIO.output(AIN1, False)

    R_Motor.ChangeDutyCycle(0)
    GPIO.output(BIN2, False)
    GPIO.output(BIN1, False)
    time.sleep(sleeptime)

# ==========================================
# 4. 主程序逻辑
# ==========================================
def main():
    
    connect_bluetooth_controller()                          # 1. 执行蓝牙连接

    
    pygame.init()                                           # 2. 初始化 Pygame (使用 dummy 模式)
    
    pygame.joystick.init()                                  # 初始化 joystick 模块

    print("等待手柄输入... (如果是第一次连接，请按一下手柄上的 PS 键)") # 提示用户操作，指导用户如何激活手柄

    try:
        while True:
                                                            # 检测是否有手柄接入
            if pygame.joystick.get_count() == 0:
                                                            # 如果没检测到，等待并重试
                time.sleep(0.5)
                continue    

            
            joystick = pygame.joystick.Joystick(0)          # 获取手柄对象,从0开始
            # 注意：在 dummy 模式下，有时需要不断调用 init
            

            # 处理事件 (必须调用，否则无法获取数据)
            pygame.event.pump()

                                                            # 获取左摇杆轴数据
            # 轴 0: 左右 (-1.0 到 1.0)
            # 轴 1: 上下 (-1.0 到 1.0)
            axis_x = joystick.get_axis(0)
            axis_y = joystick.get_axis(1)

            speed = 50                                      # 速度 (0-100)
            duration = 0.1                                  # 动作持续时间

                                                            # --- 控制逻辑 ---
            # 设置一个死区 (0.2)，防止摇杆回中时的漂移
            if abs(axis_y) < 0.2 and abs(axis_x) < 0.2:
                Car_stop(0.01)
            elif abs(axis_y) > abs(axis_x):
                                                            # 优先判断前后,当Y轴变化大于X轴时
                if axis_y < -0.3:                           # 前进（Y轴负值）
                    print("前进")
                    Moveforward(speed, duration)
                elif axis_y > 0.3:                          # 后退（Y轴正值）
                    print("后退")
                    Car_back(speed, duration)
            else:
                                                            # 判断左右,当X轴变化大于Y轴时
                if axis_x < -0.3:                           # 左转（X轴负值）
                    print("左转")
                    turnleft(speed, duration)
                elif axis_x > 0.3:                          # 右转（X轴正值）
                    print("右转")
                    turnright(speed, duration)

            time.sleep(0.05)                                # 每次循环间隔0.05秒,避免CPU占用过高

    except KeyboardInterrupt:                               # 异常处理与资源清理
        print("程序被用户终止")
    finally:
        print("清理 GPIO...")
        Car_stop(0)                                         # 小车完全停止
        GPIO.cleanup()                                      # GPIO资源释放
        pygame.quit()                                       # Pygame系统关闭

if __name__ == '__main__':                                  # 程序入口
    main()