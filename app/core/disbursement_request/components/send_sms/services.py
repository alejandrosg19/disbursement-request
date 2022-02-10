

class Service:
    @staticmethod
    def run(**kwargs):
        # TODO review means to send information

        disbursement = kwargs.get('disbursement')
        # data_to_publish = kwargs.get('data_to_publish')

        print("data to publish:")
        print(kwargs)

        return disbursement
