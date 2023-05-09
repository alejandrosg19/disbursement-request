class IncorrectState(Exception):
    def __init__(self, message):
        self.code = 400
        self.message = message


class IncorrectDateFormat(Exception):
    def __init__(self, date):
        self.code = 400
        self.message = f"the format of {date} must be AAAA-MM or AAAA-MM-DD"


class InputMissing(Exception):
    def __init__(self, inputs: None = []):
        self.code = 400
        self.message = f"Inputs {inputs} are require"
