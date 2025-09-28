from lds_neato_xv11 import LDS_Neato_XV11


class LDS_LDS02RR(LDS_Neato_XV11):
    def __init__(self):
        super().__init__()

    def init(self):
        super().init()
        self.clockwise = True  # rotation clockwise forcée

    def get_model_name(self):
        return "LDS02RR"
