class LDS_Pin:
    LDS_MOTOR_EN_PIN = 0
    LDS_MOTOR_PWM_PIN = 1


class LDS_Result:
    RESULT_OK = 0
    ERROR_TIMEOUT = -1
    ERROR_INVALID_PACKET = -2
    ERROR_CHECKSUM = -3
    ERROR_NOT_READY = -4
    ERROR_NOT_IMPLEMENTED = -5
    ERROR_NOT_CONFIGURED = -6
    ERROR_MOTOR_DISABLED = -7
    ERROR_INVALID_MODEL = -8
    ERROR_DEVICE_INFO = -9
    ERROR_DEVICE_HEALTH = -10
    ERROR_START_SCAN = -11
    ERROR_INVALID_VALUE = -12
    ERROR_UNKNOWN = -13
    ERROR_INVALID_DATA = -14
    ERROR_UNAVAILABLE = -15


class LDS_Info:
    INFO_MODEL = 1
    INFO_FIRMWARE_VERSION = 2
    INFO_HARDWARE_VERSION = 3
    INFO_SERIAL_NUMBER = 4
    INFO_DEVICE_HEALTH = 5
    INFO_SAMPLING_RATE = 6
    INFO_DEFAULT_TARGET_SCAN_FREQ_HZ = 7
    INFO_OTHER = 8


class LDS_Pin_State:
    VALUE_PWM = 0
    VALUE_LOW = -1
    VALUE_HIGH = -2
    DIR_INPUT = -3
    DIR_OUTPUT_CONST = -4
    DIR_OUTPUT_PWM = -5


class LDS:
    DEFAULT_VALUE = 0

    def __init__(self):
        self.scan_point_callback = None
        self.packet_callback = None
        self.serial_write_callback = None
        self.serial_read_callback = None
        self.motor_pin_callback = None
        self.info_callback = None
        self.error_callback = None

    def set_scan_point_callback(self, callback):
        self.scan_point_callback = callback

    def set_motor_pin_callback(self, callback):
        self.motor_pin_callback = callback

    def set_packet_callback(self, callback):
        self.packet_callback = callback

    def set_serial_read_callback(self, callback):
        self.serial_read_callback = callback

    def set_serial_write_callback(self, callback):
        self.serial_write_callback = callback

    def set_info_callback(self, callback):
        self.info_callback = callback

    def set_error_callback(self, callback):
        self.error_callback = callback

    def post_scan_point(
        self, angle_deg: float, distance_mm: float, quality: float, scan_completed: bool
    ):
        if self.scan_point_callback:
            self.scan_point_callback(angle_deg, distance_mm, quality, scan_completed)

    def post_packet(self, data, length, scan_completed: bool):
        if self.packet_callback:
            self.packet_callback(data, length, scan_completed)

    def set_motor_pin(self, value: int, pin):
        if self.motor_pin_callback:
            self.motor_pin_callback(value, pin)

    def write_serial(self, buffer, length):
        return (
            self.serial_write_callback()
            if self.serial_write_callback(buffer, length)
            else 0
        )

    def read_serial(self):
        return (
            self.serial_read_callback()
            if self.serial_read_callback
            else LDS_Result.ERROR_NOT_CONFIGURED
        )

    def post_info(self, code, info):
        if self.info_callback:
            self.info_callback(code, info)

    def post_error(self, code, error):
        if self.error_callback:
            self.error_callback(code, error)

    def set_scan_pid_sample_period_ms(self, period_ms: int):
        return LDS_Result.ERROR_NOT_IMPLEMENTED

    def set_scan_pid_coeffs(self, kp: float, ki: float, kd: float):
        return LDS_Result.ERROR_NOT_IMPLEMENTED

    def info_code_to_string(self, code: LDS_Info):
        if code == LDS_Info.INFO_MODEL:
            return "Model"
        if code == LDS_Info.INFO_FIRMWARE_VERSION:
            return "Firmware Version"
        if code == LDS_Info.INFO_HARDWARE_VERSION:
            return "Hardware Version"
        if code == LDS_Info.INFO_SERIAL_NUMBER:
            return "Serial Number"
        if code == LDS_Info.INFO_DEVICE_HEALTH:
            return "Device Health"
        if code == LDS_Info.INFO_SAMPLING_RATE:
            return "Sampling Rate Hz"
        if code == LDS_Info.INFO_DEFAULT_TARGET_SCAN_FREQ_HZ:
            return "Default Target Scan Frequency Hz"
        if code == LDS_Info.INFO_OTHER:
            return "Other"

        return "Unknown"

    def result_code_to_string(self, code: LDS_Result):
        if code == LDS_Result.RESULT_OK:
            return "OK"
        if code == LDS_Result.ERROR_TIMEOUT:
            return "Timeout error"
        if code == LDS_Result.ERROR_INVALID_PACKET:
            return "Invalid packet error"
        if code == LDS_Result.ERROR_CHECKSUM:
            return "CRC error"
        if code == LDS_Result.ERROR_NOT_READY:
            return "Not ready error"
        if code == LDS_Result.ERROR_NOT_IMPLEMENTED:
            return "Not implemented error"
        if code == LDS_Result.ERROR_NOT_CONFIGURED:
            return "Not configured error"
        if code == LDS_Result.ERROR_MOTOR_DISABLED:
            return "Motor disabled error"
        if code == LDS_Result.ERROR_INVALID_MODEL:
            return "Invalid model error"
        if code == LDS_Result.ERROR_DEVICE_INFO:
            return "Device info error"
        if code == LDS_Result.ERROR_DEVICE_HEALTH:
            return "Device health error"
        if code == LDS_Result.ERROR_START_SCAN:
            return "Start scan error"
        if code == LDS_Result.ERROR_INVALID_VALUE:
            return "Invalid Value error"

        return "Unknown result error"

    def pin_id_to_string(self, pin):
        if pin == LDS_Pin.LDS_MOTOR_EN_PIN:
            return "MOTOR_EN_PIN"
        if pin == LDS_Pin.LDS_MOTOR_PWM_PIN:
            return "MOTOR_PWM_PIN"

        return "Unknown pin"

    def pin_state_to_string(self, state: LDS_Pin_State):
        if state == LDS_Pin_State.VALUE_PWM:
            return "PWM"
        if state == LDS_Pin_State.VALUE_LOW:
            return "LOW"
        if state == LDS_Pin_State.VALUE_HIGH:
            return "HIGH"
        if state == LDS_Pin_State.DIR_INPUT:
            return "INPUT"
        if state == LDS_Pin_State.DIR_OUTPUT_CONST:
            return "OUTPUT_CONST"
        if state == LDS_Pin_State.DIR_OUTPUT_PWM:
            return "OUTPUT_PWM"

        return "Unknown state"
