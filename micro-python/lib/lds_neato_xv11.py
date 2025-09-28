from pid_v1 import PID_v1  # On réutilise la classe PID que tu as déjà
from lds import (
    LDS,
    LDS_Pin,
    LDS_Result,
    LDS_Pin_State,
)  # Classe de base à définir/adapter


class LDS_Neato_XV11(LDS):
    DEFAULT_SCAN_RPM = 300.0

    INVALID_DATA_FLAG = 1 << 7
    STRENGTH_WARNING_FLAG = 1 << 6
    CRC_ERROR_FLAG = 1 << 0
    BAD_DATA_MASK = INVALID_DATA_FLAG | STRENGTH_WARNING_FLAG

    COMMAND = 0xFA
    INDEX_LO = 0xA0
    INDEX_HI = 0xF9

    N_DATA_QUADS = 4
    N_ELEMENTS_PER_QUAD = 4

    OFFSET_TO_START = 0
    OFFSET_TO_INDEX = OFFSET_TO_START + 1
    OFFSET_TO_SPEED_LSB = OFFSET_TO_INDEX + 1
    OFFSET_TO_SPEED_MSB = OFFSET_TO_SPEED_LSB + 1
    OFFSET_TO_4_DATA_READINGS = OFFSET_TO_SPEED_MSB + 1
    OFFSET_TO_CRC_L = OFFSET_TO_4_DATA_READINGS + (N_DATA_QUADS * N_ELEMENTS_PER_QUAD)
    OFFSET_TO_CRC_M = OFFSET_TO_CRC_L + 1
    PACKET_LENGTH = OFFSET_TO_CRC_M + 1

    OFFSET_DATA_DISTANCE_LSB = 0
    OFFSET_DATA_DISTANCE_MSB = 1
    OFFSET_DATA_SIGNAL_LSB = 2
    OFFSET_DATA_SIGNAL_MSB = 3

    e_state_find_command = 0
    e_state_build_packet = 1

    def __init__(self):
        super().__init__()
        self.scan_rpm_setpoint = self.DEFAULT_SCAN_RPM
        self.motor_enabled = False
        self.e_state = self.e_state_find_command
        self.packet = bytearray(self.PACKET_LENGTH)
        self.ix_packet = 0
        self.ary_dist = [0] * self.N_DATA_QUADS
        self.ary_quality = [0] * self.N_DATA_QUADS
        self.clockwise = False
        self.pwm_val = 0.5
        self.pwm_last = 0.0
        self.scan_rpm = 0.0

        self.scan_freq_PID = PID_v1()
        self.scan_freq_PID.init(
            lambda: self.scan_rpm,
            self.pwm_val,
            lambda: self.scan_rpm_setpoint,
            3.0e-3,
            1.0e-3,
            0.0,
            PID_v1.DIRECT,
        )
        self.scan_freq_PID.set_output_limits(0, 1.0)
        self.scan_freq_PID.set_sample_time(20)
        self.scan_freq_PID.set_mode(PID_v1.AUTOMATIC)

    def init(self):
        self.motor_enabled = False
        self.clear_vars()
        self.clockwise = False
        self.pwm_val = 0.5
        self.scan_rpm = 0
        self.scan_rpm_setpoint = self.DEFAULT_SCAN_RPM
        self.enable_motor(False)

    def start(self):
        self.enable_motor(True)
        self.post_info("INFO_MODEL", self.get_model_name())
        return LDS_Result.RESULT_OK

    def stop(self):
        self.enable_motor(False)
        return LDS_Result.RESULT_OK

    def loop(self):
        while True:
            data = self.read_serial()
            if data < 0:
                break

            result = self.process_byte(data)

            if result < 0:
                self.post_error(result, "")

        if self.motor_enabled:
            self.scan_freq_PID.compute()

            if self.pwm_val != self.pwm_last:
                self.set_motor_pin(self.pwm_val, LDS_Pin.LDS_MOTOR_PWM_PIN)
                self.pwm_last = self.pwm_val

    def get_serial_baudrate(self):
        return 115200

    def get_sampling_rate_hz(self):
        return 1800

    def is_active(self):
        return self.motor_enabled

    def get_current_scan_freq_hz(self):
        return self.scan_rpm / 60.0

    def get_target_scan_freq_hz(self):
        return self.scan_rpm_setpoint / 60.0

    def get_model_name(self):
        return "NEATO XV11"

    def set_scan_target_freq_hz(self, freq):
        self.scan_rpm_setpoint = self.DEFAULT_SCAN_RPM if freq <= 0 else freq * 60.0
        return LDS_Result.RESULT_OK

    def set_scan_PID_coeffs(self, kp, ki, kd):
        self.scan_freq_PID.set_tunings(kp, ki, kd)
        return LDS_Result.RESULT_OK

    def set_scan_PID_sample_period_ms(self, sample_period_ms):
        self.scan_freq_PID.set_sample_time(sample_period_ms)
        return LDS_Result.RESULT_OK

    # ---------------------------------------------------------
    # Fonctions internes
    # ---------------------------------------------------------

    def clear_vars(self):
        self.ary_dist = [0] * self.N_DATA_QUADS
        self.ary_quality = [0] * self.N_DATA_QUADS
        self.packet = bytearray(self.PACKET_LENGTH)
        self.ix_packet = 0
        self.e_state = self.e_state_find_command

    def enable_motor(self, enable):
        self.motor_enabled = enable
        if enable:
            self.set_motor_pin(LDS_Pin_State.DIR_OUTPUT_PWM, LDS_Pin.LDS_MOTOR_PWM_PIN)
            self.set_motor_pin(self.pwm_val, LDS_Pin.LDS_MOTOR_PWM_PIN)
        else:
            self.set_motor_pin(
                LDS_Pin_State.DIR_OUTPUT_CONST, LDS_Pin.LDS_MOTOR_PWM_PIN
            )
            self.set_motor_pin(LDS_Pin_State.VALUE_LOW, LDS_Pin.LDS_MOTOR_PWM_PIN)

    def is_valid_packet(self):
        bytes_to_check = self.PACKET_LENGTH - 2
        calc_CRC_len = bytes_to_check // 2
        calc_CRC = [0] * calc_CRC_len

        for ix in range(0, bytes_to_check, 2):
            calc_CRC[ix // 2] = self.packet[ix] + (self.packet[ix + 1] << 8)

        chk32 = 0
        for val in calc_CRC:
            chk32 = (chk32 << 1) + val

        checksum = (chk32 & 0x7FFF) + (chk32 >> 15)
        checksum &= 0x7FFF

        b1a = checksum & 0xFF
        b1b = self.packet[self.OFFSET_TO_CRC_L]
        b2a = checksum >> 8
        b2b = self.packet[self.OFFSET_TO_CRC_M]

        return (b1a == b1b) and (b2a == b2b)

    def process_signal_strength(self, i_quad):
        i_offset = (
            self.OFFSET_TO_4_DATA_READINGS
            + (i_quad * self.N_DATA_QUADS)
            + self.OFFSET_DATA_SIGNAL_LSB
        )
        data_l = self.packet[i_offset]
        data_m = self.packet[i_offset + 1]
        self.ary_quality[i_quad] = data_l | (data_m << 8)

    def process_distance(self, i_quad):
        i_offset = self.OFFSET_TO_4_DATA_READINGS + (i_quad * self.N_DATA_QUADS)
        data_m = self.packet[i_offset + 1]
        if data_m & self.BAD_DATA_MASK:
            return data_m & self.BAD_DATA_MASK
        data_l = self.packet[i_offset]
        self.ary_dist[i_quad] = data_l | ((data_m & 0x3F) << 8)
        return 0

    def process_speed(self):
        low = self.packet[self.OFFSET_TO_SPEED_LSB]
        high = self.packet[self.OFFSET_TO_SPEED_MSB]
        self.scan_rpm = float((high << 8) | low) / 64.0

    def process_index(self):
        data_4deg_index = self.packet[self.OFFSET_TO_INDEX] - self.INDEX_LO
        return data_4deg_index * self.N_DATA_QUADS

    def process_byte(self, in_byte):
        result = LDS_Result.RESULT_OK
        if self.e_state == self.e_state_find_command:
            if in_byte == self.COMMAND:
                self.e_state = self.e_state_build_packet
                self.packet[self.ix_packet] = in_byte
                self.ix_packet += 1
        else:
            self.packet[self.ix_packet] = in_byte
            self.ix_packet += 1
            if self.ix_packet == self.PACKET_LENGTH:
                if self.is_valid_packet():
                    starting_angle = self.process_index()
                    self.post_packet(
                        self.packet, self.PACKET_LENGTH, starting_angle == 0
                    )
                    self.process_speed()

                    ary_invalid_data_flag = [
                        self.process_distance(ix) for ix in range(self.N_DATA_QUADS)
                    ]
                    for ix in range(self.N_DATA_QUADS):
                        if ary_invalid_data_flag[ix] == 0:
                            self.process_signal_strength(ix)

                    for ix in range(self.N_DATA_QUADS):
                        err = ary_invalid_data_flag[ix] & self.BAD_DATA_MASK
                        angle = starting_angle + ix
                        if not self.clockwise:
                            angle = (360 - angle) % 360
                        scan_completed = angle == 0
                        self.post_scan_point(
                            angle,
                            0 if err else self.ary_dist[ix],
                            self.ary_quality[ix],
                            scan_completed,
                        )
                else:
                    result = LDS_Result.ERROR_CHECKSUM
                self.clear_vars()
        return result
