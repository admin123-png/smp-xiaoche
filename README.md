# 树莓派 AI 智能小车

基于 Raspberry Pi 的多功能智能小车项目,集成电机驱动、视觉追踪、自动巡线、语音播报和蓝牙遥控等功能。使用 OpenCV 进行图像处理,Flask 提供实时视频流,通过 GPIO 直接控制 L298N 电机驱动模块。

## 功能模块

本项目包含 5 个独立的 Python 脚本,分别实现不同的功能:

| 脚本 | 功能说明 |
| --- | --- |
| [dian_ji_qu_dong.py](dian_ji_qu_dong.py) | 电机驱动基础模块,演示前进、后退、左转、右转、停止等基础运动控制 |
| [yu_yin.py](yu_yin.py) | 语音播报模块,调用百度 AI 语音合成 API,在小车运动时播放语音提示 |
| [huang_se_fang_kuai_zhui_zong.py](huang_se_fang_kuai_zong.py) | 黄色方块视觉追踪,基于 HSV 色彩空间检测目标,实时调整小车方向进行跟随 |
| [xun_xian.py](xun_xian.py) | 自动巡线模块,采用 P 比例控制算法沿黑线行驶,支持按钮启停和舵机控制 |
| [yao_cao_zuo.py](yao_cao_zuo.py) | 蓝牙手柄遥控模块,通过 PS 手柄摇杆实时控制小车运动 |

## 硬件清单

- **主控板**:Raspberry Pi(树莓派)
- **电机驱动**:L298N 双 H 桥驱动模块
- **摄像头**:USB 免驱摄像头
- **舵机控制**:PCA9685 PWM 驱动板(16 通道)
- **遥控器**:蓝牙手柄(PS 手柄)
- **其他**:直流电机 × 2、按钮、LED 指示灯

## GPIO 引脚定义

所有模块统一使用 BCM 编号模式:

| 引脚 | BCM 编号 | 功能 |
| --- | --- | --- |
| PWMA | 18 | 左电机 PWM 速度控制 |
| AIN1 | 22 | 左电机方向控制 1 |
| AIN2 | 27 | 左电机方向控制 2 |
| PWMB | 23 | 右电机 PWM 速度控制 |
| BIN1 | 25 | 右电机方向控制 1 |
| BIN2 | 24 | 右电机方向控制 2 |
| BtnPin | 19 | 启动按钮(部分模块使用) |
| Gpin | 5 | 绿色 LED 指示灯 |
| Rpin | 6 | 红色 LED 指示灯 |

## 软件依赖

在树莓派上运行前,请安装以下 Python 依赖库:

```bash
sudo apt-get update
sudo apt-get install python3-pip python3-opencv
pip3 install RPi.GPIO pygame baidu-aip flask numpy Adafruit_PCA9685
```

## 安装与运行

1. **克隆仓库到树莓派**

```bash
git clone https://github.com/<你的用户名>/<仓库名>.git
cd <仓库名>
```

2. **配置百度语音 API(仅语音模块需要)**

打开 [yu_yin.py](yu_yin.py),将以下内容替换为你自己的百度智能云凭证:

```python
App_ID = '你的App ID'
API_KEY = '你的API Key'
SECRET_KEY = '你的Secret Key'
```

> 申请地址:[百度智能云语音合成](https://cloud.baidu.com/product/speech/tts)

3. **运行对应模块**

```bash
# 电机驱动测试
sudo python3 dian_ji_qu_dong.py

# 语音播报演示
sudo python3 yu_yin.py

# 黄色方块追踪(启动后浏览器访问 http://<树莓派IP>:5000)
sudo python3 huang_se_fang_kuai_zhui_zong.py

# 自动巡线(启动后浏览器访问 http://<树莓派IP>:5000)
sudo python3 xun_xian.py

# 蓝牙手柄遥控
sudo python3 yao_cao_zuo.py
```

## 使用说明

### 视觉追踪与巡线模块

[huang_se_fang_kuai_zhui_zong.py](huang_se_fang_kuai_zhui_zong.py) 和 [xun_xian.py](xun_xian.py) 内置 Flask Web 服务器,启动后可在同一局域网内的浏览器查看实时视频流:

- 打开浏览器访问 `http://<树莓派IP地址>:5000`
- 画面中会实时显示检测状态、误差值等信息

### 巡线模块按键控制

[xun_xian.py](xun_xian.py) 通过 GPIO19 物理按钮控制启停:

- 按下按钮:启动巡线
- 再次按下:停止小车

### 蓝牙遥控模块

[yao_cao_zuo.py](yao_cao_zuo.py) 通过蓝牙连接 PS 手柄:

- 摇杆 Y 轴:控制前进/后退
- 摇杆 X 轴:控制左转/右转
- 设置死区(0.2)防止摇杆漂移

## 项目结构

```
xiaoche_code/
├── dian_ji_qu_dong.py          # 电机驱动基础模块
├── yu_yin.py                   # 语音播报模块
├── huang_se_fang_kuai_zhui_zong.py  # 黄色方块视觉追踪
├── xun_xian.py                 # 自动巡线(P控制)
├── yao_cao_zuo.py              # 蓝牙手柄遥控
├── tflite/                      # TensorFlow Lite 目标检测(扩展)
│   ├── TFLite_detection_webcam.py
│   ├── TFLite_detection_image.py
│   └── ...
└── README.md
```

## 安全提示

- 运行前请确认小车已放置在平稳地面,避免跌落损坏
- 首次测试电机方向时,建议将小车悬空架起
- 程序通过 `Ctrl + C` 可安全退出并自动清理 GPIO 资源
- `tflite/` 目录为 TensorFlow Lite 目标检测扩展资源,非核心功能

## 许可证

本项目仅供学习交流使用。

