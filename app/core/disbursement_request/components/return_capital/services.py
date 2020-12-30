class Service:
    @staticmethod
    def run(**kwargs):
        disbursement = kwargs.get('disbursement')
        data = kwargs.get('data')
        print('disbursement')
        print(disbursement)
        print('data')
        print(data)
        pass
