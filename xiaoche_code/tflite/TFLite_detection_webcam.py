######## Webcam Object Detection Using Tensorflow-trained Classifier #########
#
# Author: Evan Juras
# Date: 10/27/19
# Description: 
# This program uses a TensorFlow Lite model to perform object detection on a live webcam
# feed. It draws boxes and scores around the objects of interest in each frame from the
# webcam. To improve FPS, the webcam object runs in a separate thread from the main program.
# This script will work with either a Picamera or regular USB webcam.
#
# This code is based off the TensorFlow Lite image classification example at:
# https://github.com/tensorflow/tensorflow/blob/master/tensorflow/lite/examples/python/label_image.py
# I added my own method of drawing boxes and labels using OpenCV.

# ==========================================
# 1.导入库与多线程类定义
# ==========================================
# Import packages
# 核心逻辑是：多线程读取视频流（防止卡顿）+ TensorFlow Lite 模型推理（识别物体）+ OpenCV 绘图
import os                                                                                                                                             # 处理文件路径和系统操作
import argparse                                                                                                                                       # 导入命令行参数解析模块
import cv2                                                                                                                                            # 导入 OpenCV 计算机视觉库
import numpy as np                                                                                                                                    # 导入 NumPy 科学计算库（使用别名 np）
import sys                                                                                                                                            # 导入系统模块
import time                                                                                                                                           # 导入时间模块
from threading import Thread                                                                                                                          # 从 threading 模块导入 Thread 类
import importlib.util                                                                                                                                 # 导入 importlib 的实用工具模块

# Define VideoStream class to handle streaming of video from webcam in separate processing thread
# Source - Adrian Rosebrock, PyImageSearch: https://www.pyimagesearch.com/2015/12/28/increasing-raspberry-pi-fps-with-python-and-opencv/
# 这个类利用多线程技术，在后台不停地从摄像头读取画面。这样主程序在处理AI推理时，摄像头不会停止采集，避免了画面卡顿和延迟
#定义 VideoStream 类
class VideoStream:
    """Camera object that controls video streaming from the Picamera"""
    def __init__(self,resolution=(640,480),framerate=30):
        # Initialize the PiCamera and the camera image stream
        self.stream = cv2.VideoCapture(0)                                                                                                             # 打开摄像头（索引0通常是默认摄像头）
        ret = self.stream.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))                                                                   # 设置编码格式为MJPG，提高树莓派处理速度
        ret = self.stream.set(3,resolution[0])                                                                                                        # 设置宽度
        ret = self.stream.set(4,resolution[1])                                                                                                        # 设置高度
            
        # Read first frame from the stream
        (self.grabbed, self.frame) = self.stream.read()                                                                                               # 读取第一帧

	# Variable to control when the camera is stopped
        self.stopped = False

    def start(self):
	# Start the thread that reads frames from the video stream
        Thread(target=self.update,args=()).start()                                                                                                    # 开启子线程运行 update 函数
        return self

    def update(self):
        # Keep looping indefinitely until the thread is stopped
        while True:
            # If the camera is stopped, stop the thread
            if self.stopped:
                # Close camera resources
                self.stream.release()                                                                                                                 # 释放摄像头资源
                return

            # Otherwise, grab the next frame from the stream
            (self.grabbed, self.frame) = self.stream.read()                                                                                           # 不断读取最新帧存入 self.frame

    def read(self):
	# Return the most recent frame
        return self.frame                                                                                                                             # 返回当前最新的帧

    def stop(self):
	# Indicate that the camera and thread should be stopped
        self.stopped = True                                                                                                                           # 标记停止，线程循环会退出
# ==========================================
# 2.参数解析与配置
# ==========================================
# Define and parse input arguments
# 允许用户在命令行启动脚本时传入参数
parser = argparse.ArgumentParser()                                                                                                                    # 创建一个命令行参数解析器对象
parser.add_argument('--modeldir', help='Folder the .tflite file is located in',                                                                       # 指定TensorFlow Lite模型文件所在的目录
                    required=True)
parser.add_argument('--graph', help='Name of the .tflite file, if different than detect.tflite',                                                      # 指定模型文件名
                    default='detect.tflite')
parser.add_argument('--labels', help='Name of the labelmap file, if different than labelmap.txt',                                                     # 指定标签映射文件名
                    default='labelmap.txt')
parser.add_argument('--threshold', help='Minimum confidence threshold for displaying detected objects',                                               # 设置检测对象的最小置信度阈值
                    default=0.5)
parser.add_argument('--resolution', help='Desired webcam resolution in WxH. If the webcam does not support the resolution entered, errors may occur.',# 设置摄像头的分辨率
                    default='1280x720')
parser.add_argument('--edgetpu', help='Use Coral Edge TPU Accelerator to speed up detection',                                                         # 启用Coral Edge TPU硬件加速器
                    action='store_true')

args = parser.parse_args()                                                                                                                            # 解析命令行参数并存储到args对象

MODEL_NAME = args.modeldir                                                                                                                            #将命令行参数中指定的模型目录路径赋值给变量
GRAPH_NAME = args.graph                                                                                                                               # 获取模型文件名
LABELMAP_NAME = args.labels                                                                                                                           # 获取标签映射文件名
min_conf_threshold = float(args.threshold)                                                                                                            # 将命令行输入的置信度阈值转换为浮点数类型
resW, resH = args.resolution.split('x')                                                                                                               # 将命令行输入的分辨率字符串（如"1280x720"）按"x"分割为宽度和高度
imW, imH = int(resW), int(resH)                                                                                                                       # 将分割后的字符串转换为整数类型
use_TPU = args.edgetpu                                                                                                                                # 获取Coral Edge TPU加速器使用标志

# ==========================================
# 3.加载 TensorFlow Lite 模型
# ==========================================
# Import TensorFlow libraries
# If tflite_runtime is installed, import interpreter from tflite_runtime, else import from regular tensorflow
# If using Coral Edge TPU, import the load_delegate library
# 检查系统是否安装了轻量级的 tflite_runtime。如果安装了就用轻量版（树莓派推荐），没安装就用完整版 TensorFlow
pkg = importlib.util.find_spec('tflite_runtime')
if pkg:
    from tflite_runtime.interpreter import Interpreter
    if use_TPU:
        from tflite_runtime.interpreter import load_delegate
else:
    from tensorflow.lite.python.interpreter import Interpreter
    if use_TPU:
        from tensorflow.lite.python.interpreter import load_delegate

# If using Edge TPU, assign filename for Edge TPU model
# 自动切换模型文件名
if use_TPU:
    # If user has specified the name of the .tflite file, use that name, otherwise use default 'edgetpu.tflite'
    if (GRAPH_NAME == 'detect.tflite'):
        GRAPH_NAME = 'edgetpu.tflite'       

#获取当前工作目录，并拼接出模型文件（.tflite）和标签文件（.txt）的绝对路径
# Get path to current working directory
CWD_PATH = os.getcwd()

# Path to .tflite file, which contains the model that is used for object detection
PATH_TO_CKPT = os.path.join(CWD_PATH,MODEL_NAME,GRAPH_NAME)

# Path to label map file
PATH_TO_LABELS = os.path.join(CWD_PATH,MODEL_NAME,LABELMAP_NAME)

# 将 labelmap.txt 中的每一行读入列表 labels，用于后续将数字类别转换为文字（如 "1" -> "person"）
# Load the label map
# 加载标签
with open(PATH_TO_LABELS, 'r') as f:
    labels = [line.strip() for line in f.readlines()]

# Have to do a weird fix for label map if using the COCO "starter model" from
# https://www.tensorflow.org/lite/models/object_detection/overview
# First label is '???', which has to be removed.
# 修复 COCO 模型标签的第一个字符问题
if labels[0] == '???':
    del(labels[0])

# Load the Tensorflow Lite model.
# If using Edge TPU, use special load_delegate argument
# 加载模型
if use_TPU:
    interpreter = Interpreter(model_path=PATH_TO_CKPT,
                              experimental_delegates=[load_delegate('libedgetpu.so.1.0')])
    print(PATH_TO_CKPT)
else:
    interpreter = Interpreter(model_path=PATH_TO_CKPT)

interpreter.allocate_tensors()                                                                                                                        # 分配张量内存

# ==========================================
# 4.获取模型输入输出信息
# ==========================================
# Get model details
# 获取模型要求的输入尺寸（如 300x300）和数据类型。如果是浮点模型，后续需要对图像进行归一化处理。
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
height = input_details[0]['shape'][1]
width = input_details[0]['shape'][2]

floating_model = (input_details[0]['dtype'] == np.float32)# 判断模型是浮点型还是整型（量化模型）

input_mean = 127.5
input_std = 127.5

# Check output layer name to determine if this model was created with TF2 or TF1
# because outputs are ordered differently for TF2 and TF1 models
# 兼容 TF1 和 TF2 模型的输出索引差异
outname = output_details[0]['name']

if ('StatefulPartitionedCall' in outname): # This is a TF2 model
    boxes_idx, classes_idx, scores_idx = 1, 3, 0
else: # This is a TF1 model
    boxes_idx, classes_idx, scores_idx = 0, 1, 2

# ==========================================
# 5.主循环 实时检测
# ==========================================
# Initialize frame rate calculation
frame_rate_calc = 1
freq = cv2.getTickFrequency()

# Initialize video stream
# 启动视频流线程
videostream = VideoStream(resolution=(imW,imH),framerate=30).start()
time.sleep(1)                                                                                                                                         # 等待摄像头预热

#for frame1 in camera.capture_continuous(rawCapture, format="bgr",use_video_port=True):
while True:

    # Start timer (for calculating frame rate)
    t1 = cv2.getTickCount()                                                                                                                           # 计时开始

    # Grab frame from video stream
    # 1. 获取帧
    frame1 = videostream.read()                                                                                                                       # 从线程中获取最新图像

    # Acquire frame and resize to expected shape [1xHxWx3]
    # 2. 预处理
    frame = frame1.copy()
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)                                                                                                # BGR转RGB（模型通常需要RGB）
    frame_resized = cv2.resize(frame_rgb, (width, height))                                                                                            # 缩放至模型输入尺寸
    input_data = np.expand_dims(frame_resized, axis=0)                                                                                                # 增加维度 [1, h, w, 3]

    # Normalize pixel values if using a floating model (i.e. if model is non-quantized)
    # 归一化（如果是浮点模型）
    if floating_model:
        input_data = (np.float32(input_data) - input_mean) / input_std

    # Perform the actual detection by running the model with the image as input
    # 3. 推理
    interpreter.set_tensor(input_details[0]['index'],input_data)                                                                                      # 放入数据
    interpreter.invoke()                                                                                                                              # 执行推理


    # Retrieve detection results
    # 4. 获取结果
    boxes = interpreter.get_tensor(output_details[boxes_idx]['index'])[0] # Bounding box coordinates of detected objects
    classes = interpreter.get_tensor(output_details[classes_idx]['index'])[0] # Class index of detected objects
    scores = interpreter.get_tensor(output_details[scores_idx]['index'])[0] # Confidence of detected objects
    # 读取 -> 预处理（缩放/归一化） -> 推理 -> 获取结果（框、类别、置信度）
  

    # Loop over all detections and draw detection box if confidence is above minimum threshold
    # 5. 绘图
    for i in range(len(scores)):
        if ((scores[i] > min_conf_threshold) and (scores[i] <= 1.0)):

            # Get bounding box coordinates and draw box
            # Interpreter can return coordinates that are outside of image dimensions, need to force them to be within image using max() and min()
            # 获取坐标
            ymin = int(max(1,(boxes[i][0] * imH)))
            xmin = int(max(1,(boxes[i][1] * imW)))
            ymax = int(min(imH,(boxes[i][2] * imH)))
            xmax = int(min(imW,(boxes[i][3] * imW)))
            
            # 画框
            cv2.rectangle(frame, (xmin,ymin), (xmax,ymax), (10, 255, 0), 2)

            # Draw label
            # 画标签
            object_name = labels[int(classes[i])] # Look up object name from "labels" array using class index
            label = '%s: %d%%' % (object_name, int(scores[i]*100)) # Example: 'person: 72%'
            labelSize, baseLine = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2) # Get font size
            label_ymin = max(ymin, labelSize[1] + 10) # Make sure not to draw label too close to top of window
            cv2.rectangle(frame, (xmin, label_ymin-labelSize[1]-10), (xmin+labelSize[0], label_ymin+baseLine-10), (255, 255, 255), cv2.FILLED) # Draw white box to put label text in
            cv2.putText(frame, label, (xmin, label_ymin-7), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2) # Draw label text

    # Draw framerate in corner of frame
    # 6. 显示与计算FPS
    cv2.putText(frame,'FPS: {0:.2f}'.format(frame_rate_calc),(30,50),cv2.FONT_HERSHEY_SIMPLEX,1,(255,255,0),2,cv2.LINE_AA)

    # All the results have been drawn on the frame, so it's time to display it.
    cv2.imshow('Object detector', frame)

    # Calculate framerate
    # 计算帧率
    t2 = cv2.getTickCount()
    time1 = (t2-t1)/freq
    frame_rate_calc= 1/time1

    # Press 'q' to quit
    # 退出条件
    if cv2.waitKey(1) == ord('q'):
        break

# Clean up
# 关闭所有 OpenCV 窗口，停止视频流线程，释放摄像头
cv2.destroyAllWindows()
videostream.stop()
