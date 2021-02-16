class IncorrectState(Exception):
    def __init__(self, message):
        self.code = 400
        self.message = message
