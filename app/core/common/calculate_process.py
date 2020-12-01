class CalculateProcess:
    def __init__(self, **args):
        self.contact = args.get('contact')
        self.product = args.get('product')
        self.application = args.get('application')
        self.steps = args.get('steps')
        self.specific_date = args.get('specific_date')
        self.check_steps()

    def check_steps(self):
        if self.steps[0] != 'initialization':
            raise Exception('the first step of this product is not initialization')
        if self.steps[-1] != 'calculate':
            raise Exception('the last step of this product is not calculate')
    
    