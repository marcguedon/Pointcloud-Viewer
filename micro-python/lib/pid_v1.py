import time


class PID_v1:
    AUTOMATIC = 1
    MANUAL = 0
    DIRECT = 0
    REVERSE = 1

    def __init__(self):
        self.input = None
        self.output = None
        self.set_point = None
        self.last_time = None
        self.i_term = None
        self.last_input = None
        self.disp_kp = None
        self.disp_ki = None
        self.disp_kd = None
        self.kp = None
        self.ki = None
        self.kd = None
        self.controller_direction = None

        self.sample_time_ms = 100
        self.in_auto = False
        self.set_output_limits(0, 255)

    def init(self, input, output, set_point, kp, ki, kd, controller_direction):
        self.input = input
        self.output = output
        self.set_point = set_point
        self.set_controller_direction(controller_direction)
        self.set_tunings(kp, ki, kd)
        self.last_time = time.time() - self.sample_time_ms

    def compute(self):
        if not self.in_auto:
            return False

        now = time.time()
        time_change = now - self.last_time

        if time_change >= self.sample_time_ms:
            input = self.input()
            error = self.set_point() - input
            self.i_term += self.ki * error

            # Clamp ITerm
            self.i_term = max(self.out_min, min(self.i_term, self.out_max))

            d_input = input - self.last_input
            output = self.kp * error + self.i_term - self.kd * d_input

            # Clamp output
            output = max(self.out_min, min(output, self.out_max))
            self.output = output

            self.last_input = input
            self.last_time = now
            return True

        return False

    def set_tunings(self, kp, ki, kd):
        if kp < 0 or ki < 0 or kd < 0:
            return

        self.disp_kp = kp
        self.disp_ki = ki
        self.disp_kd = kd

        sample_time_s = self.sample_time_ms / 1000.0
        self.kp = kp
        self.ki = ki * sample_time_s
        self.kd = kd / sample_time_s

        if self.controller_direction == self.REVERSE:
            self.kp = -self.kp
            self.ki = -self.ki
            self.kd = -self.kd

    def set_sample_time(self, new_sample_time):
        if new_sample_time > 0:
            ratio = new_sample_time / self.sample_time_ms
            self.ki *= ratio
            self.kd /= ratio
            self.sample_time_ms = new_sample_time

    def set_output_limits(self, min_limit, max_limit):
        if min_limit >= max_limit:
            return

        self.out_min = min_limit
        self.out_max = max_limit

        if self.in_auto:
            current_output = self.output
            self.output = max(min_limit, min(current_output, max_limit))
            self.i_term = max(min_limit, min(self.i_term, max_limit))

    def set_mode(self, mode):
        new_auto = mode == self.AUTOMATIC

        if new_auto != self.in_auto:
            self.initialize()

        self.in_auto = new_auto

    def initialize(self):
        self.i_term = self.output
        self.last_input = self.input()
        self.i_term = max(self.out_min, min(self.i_term, self.out_max))

    def set_controller_direction(self, direction):
        if (
            hasattr(self, "in_auto")
            and self.in_auto
            and direction != self.controller_direction
        ):
            self.kp = -self.kp
            self.ki = -self.ki
            self.kd = -self.kd
        self.controller_direction = direction

    def get_kp(self):
        return self.disp_kp

    def get_ki(self):
        return self.disp_ki

    def get_kd(self):
        return self.disp_kd

    def get_mode(self):
        return self.AUTOMATIC if self.in_auto else self.MANUAL

    def get_direction(self):
        return self.controller_direction
