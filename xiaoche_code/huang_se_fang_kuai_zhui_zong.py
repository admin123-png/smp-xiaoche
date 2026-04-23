from flask import Flask, Response, render_template_string                                                    # web框架相关                                                   
import cv2                                                                                                   # OpenCV用于图像处理
import numpy as np                                                                                           # NumPy用于数值计算
import RPi.GPIO as GPIO                                                                                      # 控制树莓派GPIO引脚
import time                                                                                                  # 时间相关操作

# ==========================================
# 1. 硬件初始化
# ==========================================
#电机控制引脚定义
PWMA = 18                                                                                                    # 左电机PWM控制
AIN1 = 22                                                                                                    # 左电机方向1
AIN2 = 27                                                                                                    # 左电机方向2
PWMB = 23                                                                                                    # 右电机PWM控制
BIN1 = 25                                                                                                    # 右电机方向1
BIN2 = 24                                                                                                    # 右电机方向2

#GPIO设置
GPIO.setwarnings(False)                                                                                      # 关闭GPIO警告
GPIO.setmode(GPIO.BCM)                                                                                       # 使用BCM编号模式
# 设置所有电机控制引脚为输出模式
GPIO.setup(AIN2, GPIO.OUT)
GPIO.setup(AIN1, GPIO.OUT)
GPIO.setup(PWMA, GPIO.OUT)
GPIO.setup(BIN1, GPIO.OUT)
GPIO.setup(BIN2, GPIO.OUT)
GPIO.setup(PWMB, GPIO.OUT)

#初始化PWM控制
L_Motor = GPIO.PWM(PWMA, 100)                                                                                # 左电机，100Hz频率
L_Motor.start(0)                                                                                             # 初始化占空比0%
R_Motor = GPIO.PWM(PWMB, 100)                                                                                # 右电机，100Hz频率
R_Motor.start(0)                                                                                             # 初始化占空比0%


# ==========================================
# 2. 运动参数
# ==========================================
# 速度参数设置
SEARCH_SPEED = 35                                                                                            # 搜索旋转角度       
FORWARD_SPEED = 50                                                                                           # 前进速度
TURN_SLOW = 28                                                                                               # 慢速转向速度
TURN_FAST = 55                                                                                               # 快速转向速度

# 目标丢失计算
lost_frame_count = 0
LOST_THRESHOLD = 15                                                                                          # 丢失目标阈值

#电机控制函数
def MoveForward(speed):                                                                                      # 前进
    L_Motor.ChangeDutyCycle(speed)                                                                           # 设置左电机速度
    GPIO.output(AIN2, False)                                                                                 # 设置左电机方向
    GPIO.output(AIN1, True)
    R_Motor.ChangeDutyCycle(speed)                                                                           # 设置右电机速度
    GPIO.output(BIN2, False)                                                                                 # 设置右电机方向
    GPIO.output(BIN1, True)

def TurnLeft(speed):                                                                                         # 左转
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN2, True)
    GPIO.output(AIN1, False)
    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN2, False)
    GPIO.output(BIN1, True)

def TurnRight(speed):                                                                                        # 右转
    L_Motor.ChangeDutyCycle(speed)
    GPIO.output(AIN2, False)
    GPIO.output(AIN1, True)
    R_Motor.ChangeDutyCycle(speed)
    GPIO.output(BIN2, True)
    GPIO.output(BIN1, False)

def CarStop():                                                                                               # 停止
    L_Motor.ChangeDutyCycle(0)
    GPIO.output(AIN2, False)
    GPIO.output(AIN1, False)
    R_Motor.ChangeDutyCycle(0)
    GPIO.output(BIN2, False)
    GPIO.output(BIN1, False)

# ==========================================
# 3. 视觉处理
# ==========================================
#获取黄色HSV范围
def get_yellow_range():
    lower_yellow = np.array([20, 90, 90])                                                                    # 黄色下限
    upper_yellow = np.array([40, 255, 255])                                                                  # 黄色上限
    return lower_yellow, upper_yellow

#处理视频帧
def process_frame(frame):
    global lost_frame_count
    frame_center = 160                                                                                       # 画面中心点
    error_range = 10                                                                                         # 误差范围
    target_detected = False
    target_x = 0
    target_width = 0
    
    # 获取黄色范围
    lower_yellow, upper_yellow = get_yellow_range()

    # 图像处理流程
    imgBlur = cv2.GaussianBlur(frame, (5, 5), 2)                                                             # 高斯模糊
    imgHSV = cv2.cvtColor(imgBlur, cv2.COLOR_BGR2HSV)                                                        # 转换到HSV空间
    mask = cv2.inRange(imgHSV, lower_yellow, upper_yellow)                                                   # 创建掩码

    # 形态学操作，去除噪音
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    # 寻找轮廓
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        # 找到最大轮廓
        c = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(c)
        # 面积阈值过滤
        if area > 300:
            x, y, w, h = cv2.boundingRect(c)
            aspect_ratio = w / h                                                                             # 计算宽高比
            # 宽高比过滤，确保是方块
            if 0.7 < aspect_ratio < 1.3:
                target_x = x + w // 2                                                                        # 计算目标中心
                target_width = w
                target_detected = True
                # 绘制目标框和文字
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 255), 2)
                cv2.putText(frame, "TARGET LOCKED", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,255), 2)

    # ==================== 追踪逻辑 ====================
    if target_detected:
        lost_frame_count = 0                                                                                 # 重置丢失计算
        error = target_x - frame_center                                                                      # 计算误差
        # 根据目标宽度调整前进速度
        current_forward_speed = FORWARD_SPEED if target_width < 160 else 25

        #根据误差调整运动
        if abs(error) <= error_range:
            MoveForward(current_forward_speed)
            status = f"✅ 跟踪中 | 前进"
        elif error < -error_range:
            TurnLeft(TURN_SLOW if abs(error) < 50 else TURN_FAST)
            status = f"⬅ 跟踪中 | 左修正"
        else:
            TurnRight(TURN_SLOW if abs(error) < 50 else TURN_FAST)
            status = f"➡ 跟踪中 | 右修正"
    else:
        lost_frame_count += 1                                                                                # 增加丢失计数
        # 超过阈值后开始搜索
        if lost_frame_count > LOST_THRESHOLD:
            TurnLeft(SEARCH_SPEED)
            status = f"🔍 寻找中 | 丢帧:{lost_frame_count}"
        else:
            CarStop()
            status = f"⏳ 等待目标 | 丢帧:{lost_frame_count}"
    
    # 显示状态信息
    cv2.putText(frame, f"Status: {status}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0,0,255), 2)
    return frame

# ==========================================
# 4. 视频流服务
# ==========================================
#创建Flask应用
app = Flask(__name__)

#初始化摄像头
camera = cv2.VideoCapture(0)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 320)                                                                    # 设置分辨率
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

# 生成视频帧
def generate_frames():
    while True:
        success, frame = camera.read()                                                                       # 读取帧
        if not success:
            break
        frame = process_frame(frame)                                                                         # 处理帧
        ret, buffer = cv2.imencode('.jpg', frame)                                                            # 编码为JPEG
        frame = buffer.tobytes()
        # 生成MJPEG格式的响应
        yield (b'--frame\r\n'
               b'Content-Type:image/jpeg\r\n\r\n' + frame + b'\r\n')

# Web界面
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>稳定追踪小车</title>
    <style>
        body { background:#1a1a1a; color:#fff; text-align:center; font-family:Arial; }
        img { border:3px solid #ffc107; border-radius:10px; margin-top:20px; }
    </style>
</head>
<body>
    <h1>🎯 黄色方块稳定追踪小车</h1>
    <img src="{{ url_for('video_feed') }}">
</body>
</html>
"""
# Web路由
# 定义网站的根路径访问点，当用户访问 http://<树莓派IP>:5000/ 时触发
@app.route('/')                                                                                              # 是Flask的路由装饰器，将根URL路径映射到index()函数
def index():                                                                                                 # 使用render_template_string()方法将预定义的HTML模板字符串渲染为完整的HTML文档
    return render_template_string(HTML_TEMPLATE)

# 提供实时视频流服务，为HTML页面中的<img>标签提供动态更新的视频帧
@app.route('/video_feed')                                                                                    # 将/video_feed路径映射到video_feed()函数
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')                 # 对象将生成器返回的帧数据包装为HTTP响应
                                                                                                             # 指定使用MJPEG流媒体格式
                                                                                                             # 表示这是一个多部分响应，浏览器会持续接收并替换前一帧
                                                                                                             # 定义了帧与帧之间的分隔标记

# ==========================================
# 5. 主程序
# ==========================================
if __name__ == '__main__':
    try:
        print("系统启动...正在复位舵机...")
        time.sleep(1.5)                                                                                      # 等待舵机转动到位
        CarStop()
        
        print("启动完成: http://<树莓派IP>:5000")
        app.run(host='0.0.0.0', port=5000, threaded=True)
        
    except KeyboardInterrupt:
        print("程序退出")
    finally:
        camera.release()
        CarStop()
        # 退出时也保持安全角度
        set_servo_angle(4, 90)
        set_servo_angle(5, 145)
        GPIO.cleanup()
        print("资源已释放")
