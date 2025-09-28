import time
import math
import struct
import socket
import network
import machine
from lds import LDS_Pin, LDS_Pin_State
from lds_lds02rr import LDS_LDS02RR

WIFI_SSID = "Bbox-94877792"
WIFI_PASSWORD = "ZyDT1WW2UGV5LV9D6P"

SERVER_IP = "192.168.1.76"
SERVER_PORT = 8080

point_buffer = []

LIDAR_GPIO_EN = 19
LIDAR_GPIO_RX = 9  # GP9
LIDAR_GPIO_TX = 8  # GP8
LIDAR_GPIO_PWM = 15

INVERT_PWM_PIN = False

PRINT_EVERY_NTH_POINT = 20

lidar_uart = machine.UART(
    1, baudrate=115200, tx=machine.Pin(LIDAR_GPIO_TX), rx=machine.Pin(LIDAR_GPIO_RX)
)
pwm_pin = machine.PWM(machine.Pin(LIDAR_GPIO_PWM))
pwm_pin.freq(10000)
pwm_pin.duty_u16(0)

lidar = LDS_LDS02RR()


def lidar_serial_read_callback():
    if lidar_uart.any():
        return lidar_uart.read(1)[0]
    return -1


def lidar_serial_write_callback(data):
    return lidar_uart.write(data)


def lidar_motor_pin_callback(value, lidar_pin):
    pin = LIDAR_GPIO_EN if lidar_pin == LDS_Pin.LDS_MOTOR_EN_PIN else LIDAR_GPIO_PWM

    if value <= LDS_Pin_State.DIR_INPUT:
        if value == LDS_Pin_State.DIR_OUTPUT_PWM:
            pwm_pin.freq(10000)
            pwm_pin.duty_u16(0)
        else:
            machine.Pin(
                pin,
                machine.Pin.IN if value == LDS_Pin_State.DIR_INPUT else machine.Pin.OUT,
            )
        return

    if value < LDS_Pin_State.VALUE_PWM:
        machine.Pin(pin, machine.Pin.OUT)
        machine.Pin(pin).value(1 if value == LDS_Pin_State.VALUE_HIGH else 0)
    else:
        v = 1 - value if INVERT_PWM_PIN else value
        pwm_pin.duty_u16(int(v * 65535))


def lidar_scan_point_callback(angle_deg, distance_mm, quality, scan_completed):
    if not hasattr(lidar_scan_point_callback, "i"):
        lidar_scan_point_callback.i = 0
    i = lidar_scan_point_callback.i

    if i % PRINT_EVERY_NTH_POINT == 0:
        angle_rad = angle_deg * math.pi / 180.0
        x = distance_mm * math.cos(angle_rad) / 1000.0
        y = distance_mm * math.sin(angle_rad) / 1000.0
        z = 0.0

        point_buffer.extend([x, y, z])

    i += 1
    lidar_scan_point_callback.i = i

    if scan_completed:
        lidar_scan_point_callback.i = 0
        data_len = len(point_buffer) * 4  # float32 = 4 bytes
        if "client" in globals() and client:
            header = bytearray(
                [
                    (data_len >> 24) & 0xFF,
                    (data_len >> 16) & 0xFF,
                    (data_len >> 8) & 0xFF,
                    data_len & 0xFF,
                ]
            )
            client.send(header)
            client.send(bytearray(struct.pack(f"{len(point_buffer)}f", *point_buffer)))
        point_buffer.clear()


def lidar_info_callback(code, info):
    print("LiDAR info:", lidar.info_code_to_string(code), info)


def lidar_error_callback(code, aux_info):
    print("LiDAR error:", lidar.result_code_to_string(code), aux_info)


def lidar_packet_callback(packet, length, scan_completed):
    pass


wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(WIFI_SSID, WIFI_PASSWORD)
print("Connecting to Wi-Fi...", end="")
while not wlan.isconnected():
    print(".", end="")
    time.sleep(0.5)
print("\nConnected! IP:", wlan.ifconfig()[0])

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

try:
    client.connect((SERVER_IP, SERVER_PORT))
    print("Connected to server!")
except OSError as e:
    print("Failed to connect to server:", e)

lidar.set_scan_point_callback(lidar_scan_point_callback)
lidar.set_packet_callback(lidar_packet_callback)
lidar.set_serial_write_callback(lidar_serial_write_callback)
lidar.set_serial_read_callback(lidar_serial_read_callback)
lidar.set_motor_pin_callback(lidar_motor_pin_callback)
lidar.set_info_callback(lidar_info_callback)
lidar.set_error_callback(lidar_error_callback)

lidar.init()
print("LiDAR model", lidar.get_model_name())
result = lidar.start()
print("Start result:", lidar.result_code_to_string(result))

while True:
    lidar.loop()
