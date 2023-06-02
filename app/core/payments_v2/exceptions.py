
class InvalidFormatDate(Exception):
    def __init__(self):
        self.code = 2003
        self.message = 'does not match format %Y-%m-%d %H:%M:%S'
