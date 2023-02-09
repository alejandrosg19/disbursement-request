import requests
# INFO PYMENTS
"""

YA QUEDOOOO
*****************************************************************
**Desembolso [671889506 - 636a91349950a41d0a7214c3]:
**Credit line [632b6499d4fecb61599bfcd4]:

**Pagos Ya eliminados,

Ya esta hecho ID: 1702
ID: 1202
date_at: 2022-12-07
delete_at: 2023-02-08 12:14:16
amount: 9.72
capital: 0E-10

Ya esta hecho ID: 1703
ID: 1303
date_at: 2022-12-19
delete_at: 2023-02-08 12:14:16
amount: 43.38
capital: 34.41

ID: 1460
date_at: 2023-01-11
delete_at: 2023-02-08 12:12:53
capital: 59.94

YA QUEDOOOO MAN
*****************************************************************
**Desembolso [611457116] - 63a5f934b6c6e8875247768f:
**Credit line [632b6499d4fecb61599bfcd4]:
Desembolso no tiene pagos eliminados


*****************************************************************
**Desembolso [927549544] - 63275e42eacb1e0364c939f8:
**Credit line [6326da8dd4fecb61599bf3c9]:

ID: 1571
date_at: 2023-02-05
deleted_at": 2023-02-07
capital: 1.91

*****************************************************************
**Desembolso [261643166] - 638eafb93bc70d1bed3efb0a:
**Credit line [6326da8dd4fecb61599bf3c9]:
El desembolso no tiene pagos eliminados

*****************************************************************
**Desembolso [038776368] - 6335aa00a07c69ee5ddef165:
**Credit line [63287f7ce3b61a25869bf715]:
ID: 1064
date_at: 2022-11-22
delete_at: 2023-02-07
capital: 105.23

*****************************************************************
**Desembolso [020787431] - 6339d1d3b9fe639c0133a504:
**Credit line [63287f7ce3b61a25869bf715]:
ID: 1065
date_at: 2022-11-22
delete_at: 2023-02-07 15:12:49
capital: 0E-10

*****************************************************************
**Desembolso [262383269] - 634c6fe2fd81b7d4683f83e9:
**Credit line [63287f7ce3b61a25869bf715]:
Desembolso No tiene pagos eliminados

*****************************************************************
**Desembolso [000698636] - 636eb5fc8181333e4bdf6797:
**Credit line [63431ee0d429ecebb66609ac]:
Desembolso No tiene pagos eliminados.

*****************************************************************
**Desembolso [337258316] - 63421ba6af17d54397965e96:
**Credit line [6326b7dce3b61a25869bf509]:

"id": "1232"
deleted_at: "2023-02-08 09:26:47",
"date_at": "2022-12-09"
"capital": "40.8800000000"

*****************************************************************
**Desembolso [546322102] - 63461b4afd81b7d4683f80cb:
**Credit line [6326b7dce3b61a25869bf509]:
Desembolso No tiene pagos eliminados

*****************************************************************
**Desembolso [305218627] - 635dbbd49950a41d0a72109b:
**Credit line [6326b7dce3b61a25869bf509]:

"id": "1235"
"deleted_at": "2023-02-08 09:27:40"
"date_at": "2022-12-09"
"capital": "0E-10"

*****************************************************************
**Desembolso [506269066] - 633378f3eacb1e0364c9476e:
**Credit line [63282144d4fecb61599bf548]:
Desembolso No tiene pagos eliminados

*****************************************************************
**Desembolso [911920396] - 637d4d761295674773829338:
**Credit line [63282144d4fecb61599bf548]:
Desembolso No tiene pagos eliminados

*****************************************************************
**Desembolso [715485350] - 632cb1b3eacb1e0364c9401a:
**Credit line [6326bea8d4fecb61599bf3b1]:
Desembolso No tiene pagos eliminados

*****************************************************************
**Desembolso [552131438] - 636d8b419950a41d0a7215a2:
**Credit line [6326bea8d4fecb61599bf3b1]:
Desembolso No tiene pagos eliminados

*****************************************************************
**Desembolso [148302396] - 63220209eacb1e0364c938d2:
**Credit line [6321e748d4fecb61599bf227]:
"id": "1529"
"date_at": "2023-01-22"
"capital": "0.4700000000",
"deleted_at": "2023-02-08 09:36:34",

*****************************************************************
**Desembolso [567432439] - 6328f722eacb1e0364c93b04:
**Credit line [6321e748d4fecb61599bf227]:

"id": "1381"
"date_at": "2022-12-27"
"capital": "34.9000000000"
"deleted_at": "2023-02-08 09:36:55"

*****************************************************************
**Desembolso [842024525] - 6349f3f0fd81b7d4683f82a6:
**Credit line [6321e748d4fecb61599bf227]:
Desembolso No tiene pagos eliminados


*****************************************************************
**Desembolso [325219989] - 63658e3f9950a41d0a72133e:
**Credit line [6321e748d4fecb61599bf227]:
Desembolso No tiene pagos eliminados

*****************************************************************
**Desembolso [508654821] - 634afd72fd81b7d4683f82f1:
**Credit line [63266ac0d4fecb61599bf375]:
Desembolso No tiene pagos eliminados

*****************************************************************
**Desembolso [589350214] - 6334bab3a07c69ee5ddef10b:
**Credit line [632870f4d4fecb61599bf56c]:
Desembolso No tiene pagos eliminados

*****************************************************************
**Desembolso [109802375] - 6331dbe5eacb1e0364c94592:
**Credit line [6320a5f4e3b61a25869bf2bd]:

"id": "1372"
"date_at": "2022-12-24"
"capital": "164.3000000000",
"deleted_at": "2023-02-08 09:43:53",

*****************************************************************
**Desembolso [846665700] - 63814f971bba1642c16f5a8c:
**Credit line [6320a5f4e3b61a25869bf2bd]:
Desembolso No tiene pagos eliminados

"""

payments_to_recalculate = [
    # {"671889506": "1202"}, #The value 59.94 exceeds - LISTO OK
    # {"611457116": "1461"}, #The value 20.82 exceeds # LISTO OK
    # {"927549544": "719"}, #The value 366.39
    # {"261643166": "1332"}, #The value 184.41
    # {"038776368": "781"}, # The value 30.07 exceeds
    # {"020787431": "914"}, # The value 99.49 exceeds
    # {"262383269": "915"}, # The value 54.75 exceeds
    # {"000698636": "1342"}, # The value 38.76
    # {"337258316": "1203"}, # The value 56.85
    # {"546322102": "1204"}, # The value 44.71 ex
    # {"305218627": "1206"}, #The value 54.0 exceeds
    # {"506269066": "1390"}, #The value 293.35 exceeds
    # {"911920396": "1391"}, #The value 77.8 exceeds
    # {"715485350": "885"}, #The value 155.35
    # {"552131438": "1386"}, #The value 124.28
    # {"148302396": "818"}, #The value 209.61 exceeds
    # {"567432439": "819"}, # The value 45.38 exceeds
    # {"842024525": "820"}, # The value 32.98 exceeds
    # {"325219989": "1259"}, # The value 44.64 exceeds
    # {"508654821": "1242"}, # The value 91.29 exceeds
    # {"589350214": "752"}, # The value 89.34 exceeds
    # {"109802375": "1088"}, # The value 133.47 exceeds
    # {"846665700": "1374"}, #The value 71.67 exceeds
]

url = "https://disbursement-request.waldospay.com.mx/api/v1/re-amortization-payments"
headers = {
    'x-api-key': 'Y3OlqEaDnU9U9tUDBt0Q862dfQefvkbZ2Ph9zu1J',
    'Content-Type': 'application/json'
}


def amortize_payments(payment: dict):
    payload = {"amortization": [payment], "is_amortized": False}
    response = requests.request("POST", url, headers=headers, json=payload)
    return response


if __name__ == "__main__":
    payments_to_try = []
    payments_success = []
    total_pay = 0
    for pay in payments_to_recalculate:
        reference = list(pay)[0]
        try:
            request = amortize_payments(pay)
            if request.status_code != 200:
                payments_to_try.append(reference)
                print(f"error disbursement {reference}: {request.text}")
            else:
                payments_success.append(reference)
                print(f"Success disbursement {reference}: {request.text}")

        except Exception as e:
            print(f"error disbursement {pay}: {e}")
            payments_to_try.append(reference)

    print(f"PAGOS A REINTENTAR: {payments_to_try}")
    print(f"PAGOS EXITOSOS: {payments_success}")
