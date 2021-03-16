import random

class number_luhn:

    @staticmethod
    def get_number(prefix,uids):
        is_unique = False
        uid_candidate = None   
        uids_list = number_luhn.uids_list(uids)
        while(not is_unique):
            uid_candidate = number_luhn.number_candidate(prefix)
            is_unique = uid_candidate not in uids_list
        return uid_candidate    

    @staticmethod
    def uids_list(uids):
        uids_list = []
        for uid in uids:
            uids_list.append(uid['uid'])
        return uids_list    

    @staticmethod
    def number_candidate(prefix):
        uid_candidate = 0
        uid_candidate = number_luhn.get_broad_random_num(prefix)
        validation_digit = number_luhn.get_validation_digit(uid_candidate)
        uid_candidate = list(uid_candidate)
        uid_candidate[-1]=validation_digit
        uid_candidate = "".join(map(str, uid_candidate))
        return uid_candidate    

    @staticmethod
    def get_broad_random_num(prefix):
        low_limit = 999
        mid_limit = 999999
        high_limit = 999999999 
        num = random.randint(1,9)
        if num>= 1 and num <=3:
            num=random.randint(1,low_limit)
        elif num>=4 and num <=6:
            num=random.randint(1000,mid_limit)
        else:
            num=random.randint(1000000,high_limit)
        num = str(prefix)+str(num).rjust(len(str(high_limit)),'0')
        return num  

    @staticmethod
    def get_validation_digit(uid):
        sum = 0
        i=sum
        uid = list(uid)
        uid[-1]=0
        numbers_uid = uid[::-1]
        for number in numbers_uid:
            i += 1
            number = int(number)
            modulo = divmod(((number*2) if (i%2==0) else number),10)
            for posicion in modulo:
                sum+=posicion 
        return (10 - (sum % 10)) % 10

