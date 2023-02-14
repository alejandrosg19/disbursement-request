import requests

payments_to_recalculate = [
    {"846665700": "1374"}  # Example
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
