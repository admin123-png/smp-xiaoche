from flask import Flask, Response, render_template_string                                                       # 导入Flask Web框架核心组件(Flask:创建web应用,Response:创建HTTP响应,render_template_string:直接渲染HTML字符串)                  
import cv2                                                                                                      # 导入OpenCV库，用于图像处理和视频流
import numpy as np                                                                                              # 提供高效的数值计算和数组操作                    
import RPi.GPIO as GPIO                                                                                         # 导入控制树莓派GPIO引脚                     
import time                                                                                                     # 提供时间控制功能（延时、计时）
import Adafruit_PCA9685                                                                                         # 导入PWM控制库

# ==========================================
# 1. 硬件引脚定义 (L298N + 按钮)
# ==========================================
PWMA = 18                                                                                                       # 左轮速度
AIN1 = 22                                                                                                       # 左轮方向
AIN2 = 27
PWMB = 23                                                                                                       # 右轮速度
BIN1 = 25                                                                                                       # 右轮方向
BIN2 = 24


BUTTON_PIN = 19                                                                                                 # 按钮引脚 (BCM 19)

GPIO.setmode(GPIO.BCM)                                                                                          # 使用BCM引脚编号模式
GPIO.setup([AIN1, AIN2, PWMA, BIN1, BIN2, PWMB], GPIO.OUT)                                                      # 设置电机控制引脚为输出模式
GPIO.setup(BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)                                                       # 设置按钮为输入模式，开启上拉电阻 (按下时为 LOW)

# 初始化PWM对象
pwm_left = GPIO.PWM(PWMA, 100)                                                                                  # 创建左右电机的PWM控制器,频率100Hz
pwm_right = GPIO.PWM(PWMB, 100)
pwm_left.start(0)                                                                                               # 初始占空比0%，电机静止
pwm_right.start(0)

# ==========================================
# 2. 核心参数 ( P 控制)
# ==========================================
BASE_SPEED = 40                                                                                                 # 基础直行速度 (0-100)
KP = 0.4                                                                                                        # 比例系数 (转向灵敏度,值越大转向越灵敏)

# ==========================================
# 3. 全局状态变量
# ==========================================
is_running = False                                                                                              # 初始状态为停止
last_button_state = True                                                                                        # 用于检测按钮边沿 (True 表示未按下)

# ==========================================
# 4. 电机控制(设置左右电机速度)
# ==========================================
def set_motor(speed_left, speed_right):
    speed_left = int(np.clip(speed_left, 0, 100))                                                               # 确保速度值在0-100范围内
    speed_right = int(np.clip(speed_right, 0, 100))

    GPIO.output(AIN1, GPIO.HIGH)
    GPIO.output(AIN2, GPIO.LOW)
    pwm_left.ChangeDutyCycle(speed_left)                                                                        # 调整PWM占空比控制速度

    GPIO.output(BIN1, GPIO.HIGH)
    GPIO.output(BIN2, GPIO.LOW)
    pwm_right.ChangeDutyCycle(speed_right)

def stop():                                                                                                     # 停止小车(左右电机速度设为0)
    set_motor(0, 0)

# ==========================================
# 5. 视觉处理 + 按钮逻辑
# ==========================================
def process_frame(frame):                                                                                       # 处理视频帧并控制小车
    global is_running, last_button_state                                                                        # 接收摄像头捕获的帧，返回处理后的帧

    # --- 按钮检测逻辑 ---
    current_button_state = GPIO.input(BUTTON_PIN)

    # 检测下降沿 (从松开变为按下)
    if last_button_state == True and current_button_state == False:
        is_running = not is_running                                                                             # 切换状态
        time.sleep(0.2)                                                                                         # 简单消抖

    last_button_state = current_button_state                                                                    # 更新按钮的上一次状态

    height, width = frame.shape[:2]                                                                             # 视频帧的高度和宽度
    midpoint = width // 2                                                                                       # 图像水平中点，用于计算偏差
                                                                                                                
    # 在画面上显示当前状态
    if is_running:
        cv2.putText(frame, "Status: RUNNING", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)            # 在画面左上角(10,60)位置显示绿色文字"Status: RUNNING",使用OpenCV的putText函数，字体为SIMPLEX，大小1，绿色(0,255,0)，线宽2
    else:
        cv2.putText(frame, "Status: STOPPED (Press Btn)", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)#显示红色文字"Status: STOPPED (Press Btn)"，提示用户需要按键启动
        stop()                                                                                                  # 如果没启动，强制停车
        return frame                                                                                            # 直接返回，不执行巡线算法

    # 巡线算法                                                                                                  # 图像处理与线检测                                                                                                       
    roi = frame[150:height, :]                                                                                  # 定义感兴趣区域（ROI），只处理图像下半部分
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)                                                                # 转换为灰度图像
    _, binary = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY_INV)                                            # 二值化处理，黑线变白，背景变黑

    histogram = np.sum(binary, axis=0)                                                                          # 计算水平方向像素和，用于定位黑线位置

    # P控制巡线算法
    if np.max(histogram) > 5000:                                                                                # 检查是否检测到足够明显的黑线
        line_center = np.argmax(histogram)                                                                      # 找到黑线中心位置
        error = line_center - midpoint                                                                          # 计算与图像中点的偏差
        adjust = error * KP                                                                                     # 计算转向调整量（P控制）

        speed_l = BASE_SPEED + adjust                                                                           # 调整左右电机速度，实现转向
        speed_r = BASE_SPEED - adjust                                                                           # 调整左右电机速度，实现转向

        set_motor(speed_l, speed_r)                                                                             # 计算出的速度值应用到实际电机

        cv2.line(frame, (line_center, 150), (line_center, height), (0, 0, 255), 2)                              # 在画面上绘制红色垂直线，直观显示检测到的线路位置
        cv2.putText(frame, f"Err: {int(error)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)         # 在左上角显示绿色误差值
    else:
        stop()                                                                                                  # 立即停止
        cv2.putText(frame, "LOST", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)                       # 在画面上显示红色"LOST"状态

    return frame

# ==========================================
# 6. Web服务器
# ==========================================
app = Flask(__name__)                                                                                           # 创建Flask应用实例
camera = cv2.VideoCapture(0)                                                                                    # 打开默认摄像头
#设置视频帧尺寸为320x240
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 320)                                                                       
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

#生成视频流帧
def generate_frames():
    while True:                                                                                                 # 无限循环执行
        success, frame = camera.read()                                                                          # 从摄像头读取单帧图像,返回1.布尔值，表示读取是否成功，2.实际捕获的图像数据
        if not success: break                                                                                   # 若读取失败，立即终止循环
        frame = process_frame(frame)                                                                            # 调用外部处理函数对原始图像进行处理
        ret, buffer = cv2.imencode('.jpg', frame)                                                               # 将处理后的图像转换为JPEG格式,ret：编码成功与否的标志,buffer：包含JPEG数据的内存缓冲区
        
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')                     #生成符合MJPEG协议的字节流
        # 添加帧边界标记 --frame
        # 设置内容类型头 Content-Type: image/jpeg
        # 拼接JPEG图像数据
        # 添加帧结束标记 \r\n



@app.route('/')                                                                                                 # 定义主页路由                                                                                
def index():  
    # 返回HTML页面，包含视频流显示区域         
    # 页面标题为"简易巡线小车"
    # 视频区域有绿色边框                                                                                          
    return render_template_string('''                                                                                                                                         
    <html><head><title>简易巡线小车</title></head>
    <body style="background:#000; text-align:center;">
        <h1 style="color:#0f0;">P控制巡线模式</h1>
        <img src="/video_feed" style="border:2px solid #0f0;">
    </body></html>
    ''')

@app.route('/video_feed')                                                                                       # 定义视频流路由
def video_feed():                                                                                               # 返回视频流响应
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')                    # mimetype：指定为multipart流格式

# ==========================================
# 7. 主程序
# ==========================================
if __name__ == '__main__':
    try:
        pca = Adafruit_PCA9685.PCA9685(address=0x40, busnum=1)                                                  # 初始化PCA9685
        pca.set_pwm_freq(50)                                                                                    # 设置PWM频率为50Hz（舵机标准）
        
                                                                                                                # 舵机通道和角度定义
        SERVO_CHANNEL = 4                                                                                       # 舵机连接在PWM4通道
        SERVO_DOWN_ANGLE = 90                                                                                   # 向下摆动角度（根据实际调整）
        SERVO_INIT_ANGLE = 0                                                                                    # 初始位置角度（根据实际调整）
        
                                                                                                                # 程序启动时设置舵机向下
        print("设置舵机向下...")
        pca.set_pwm(SERVO_CHANNEL, 0, int(SERVO_DOWN_ANGLE / 180 * 4095))                                       # 通过PCA9685芯片向指定舵机通道发送PWM信号，控制舵机旋转到特定角度
        time.sleep(1)                                                                                           # 等待舵机到位
        
        print("启动简易巡线程序...")
        time.sleep(2)
        app.run(host='0.0.0.0', port=5000, threaded=True)
    except KeyboardInterrupt:                                                                                   # 捕获Ctrl+C中断
        print("程序中断")
    finally:                                                                                                    # 确保程序退出时释放资源
        print("复位舵机...")
        pca.set_pwm(SERVO_CHANNEL, 0, int(SERVO_INIT_ANGLE / 180 * 4095))
        time.sleep(1)                                                                                           # 等待舵机到位
        
        stop()                                                                                                  # 停止小车
        GPIO.cleanup()                                                                                          # 清理GPIO资源
        camera.release()                                                                                        # 释放摄像头
