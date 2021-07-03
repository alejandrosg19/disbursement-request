
from falcon import testing
from config import app as myapp
#from app.api.v1.serializers import ResponseSerializer


class InitApplicationCase(testing.TestCase):
    def setUp(self):
        super(InitApplicationCase, self).setUp()
        self.app = myapp
        self.contact_id = "111111111"
        self.product_id = "111111111"
        self.credit_line_uid = "1111111"
        self.disbursement_id = "111111"
        self.company_uid = "11111111"
        self.disbursement_state = "disbursement-request-paid"

        self.contact_not_found = {'code': 100, 'message': 'contact not found'}
        self.company_not_found = {'code': 404, 'message': 'company not found'}


class TestApplicationRoutes(InitApplicationCase):
    # ApplicationTransitionView
    def test_disbursements_transitions_get_error_contact(self):
        new_state = "1"
        url = "/api/contacts/{}/disbursement/{}/change-state/{}"

        result = self.simulate_post(url.format(
            self.contact_id,
            self.disbursement_id,
            new_state), json={
            "startDate": "2020-07-19"
        }
        )
        self.assertEqual(result.json, self.contact_not_found)

    # DisbursementPaymentView
    def test_get_payments_error_contact(self):
        url = "/api/contacts/{}/disbursements/payments"

        result = self.simulate_get(url.format(
            self.contact_id)
        )
        self.assertEqual(result.json, self.contact_not_found)

    # DisbursementBankInfoView
    def test_save_bank_info_error_contact(self):
        url = "/api/contacts/{}/disbursement/{}/bank-info"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.disbursement_id
        ), json={
            "destination_account_owner_name": "1323",
            "destination_bank_key": "33",
            "destination_bank_name": "AA",
            "destination_account_type": "TYPE",
            "destination_account_num": "BBB",
            "origin_bank_name": "ORIGIN",
            "origin_account_type": "C",
            "origin_account_num": "232323"
        }

        )
        self.assertEqual(result.json, self.contact_not_found)

    # DisbursementAmountToPayView
    def test_amount_to_pay_error_contact(self):
        url = "/api/contacts/{}/disbursement/{}/amount-to-pay"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.disbursement_id
        ), json={
            "startDate": "2020-07-19"
        }
        )
        self.assertEqual(result.json, self.contact_not_found)

    # DisbursementForgiveView
    def test_forgive_error_contact(self):
        url = "/api/contacts/1{}/disbursement/{}/forgive"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.disbursement_id
        ), json={}
        )
        self.assertEqual(result.json, self.contact_not_found)

    # DisbursementPrepaidView
    def test_prepaid_error_contact(self):
        url = "/api/contacts/{}/disbursement/{}/prepaid"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.disbursement_id
        ), json={
            "scope": "prepaid",
            "name": "name",
            "value": 1,
            "description": "description",
            "binded_to": "binded_to",
            "code": 1,
            "meta_info": "meta_info"
        }

        )
        self.assertEqual(result.json, self.contact_not_found)

    # CompaniesDisbuersementsView
    def test_get_disbursements_error_company(self):
        url = "/api/companies/{}/disbursements"
        result = self.simulate_get(url.format(
            self.contact_id
        )
        )
        self.assertEqual(result.json, self.company_not_found)

    # CompaniesDisbuersementsByStateView
    def test_get_disbursements_states_error_company(self):
        url = "/api/companies/{}/disbursements/states/{}"
        result = self.simulate_get(url.format(
            self.contact_id,
            self.disbursement_state
        )
        )
        self.assertEqual(result.json, self.company_not_found)

    # DisbursementView
    def test_create_disbursement_error_contact(self):
        url = "/api/contacts/{}/product/{}/disbursement"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.product_id), json={
            "startDate": "2021-03-26",
            "principalAmount": "100000",
            "numberOfPeriods": "10"
        }
        )
        self.assertEqual(result.json, self.contact_not_found)

    def test_get_disbursement_active_error_contact(self):
        url = "/api/contacts/{}/product/{}/disbursement/is_active"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.product_id), json={}
        )
        self.assertEqual(result.json, self.contact_not_found)

    def test_get_disbursement_open_error_contact(self):
        url = "/api/contacts/{}/product/{}/disbursement/is_open"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.product_id), json={}
        )
        self.assertEqual(result.json, self.contact_not_found)


    # def test_update_constants_error_contact(self):
    #     url = "/api/contacts/{}/disbursement/{}/calc-config"
    #     result = self.simulate_post(url.format(
    #             self.contact_id,
    #             self.disbursement_id
    #         ), json={
    #             "constants": ResponseSerializer
    #             .get_response_serializer("InfoConstantsResponseSerializer")
    #         }
    #     )
    #     self.assertEqual(result.json, self.contact_not_found)

    # def test_disbursement_forms_error_contact(self):
    #     url = "/api/contacts/{}/disbursement/{}/forms"
    #     result = self.simulate_post(url.format(
    #             self.contact_id,
    #             self.disbursement_id
    #         ), json=ResponseSerializer.get_response_serializer
    #                  ("PaymentPlanResponse")["0"]["ContactInfo"]
    #     )
    #     self.assertEqual(result.json, self.contact_not_found)

    def test_get_disbursements_to_filters_error_contact(self):
        url = "/api/contacts/{}/product/{}/disbursement"
        result = self.simulate_get(url.format(
            self.contact_id,
            self.product_id
        )
        )
        self.assertEqual(result.json, self.contact_not_found)

    def test_get_calculator_config_error_contact(self):
        url = "/api/contacts/{}/disbursement/{}/get-calc-config"
        result = self.simulate_get(url.format(
            self.contact_id,
            self.disbursement_id
        )
        )
        self.assertEqual(result.json, self.contact_not_found)

    # ApplicationPaymentPlanView
    def test_contact_calculate_error_contact(self):
        url = "/api/contacts/{}/product/{}/contact_calculate"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.contact_id
        ), json={
            "startDate": "2020-07-02",
            "principalAmount": "530000",
            "numberOfPeriods": "2"
        }
        )
        self.assertEqual(result.json, self.contact_not_found)

    # CredirLineView
    def test_create_line_error_contact(self):
        url = "/api/credit_line/client/{}/product/{}/create"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.product_id
        ), json={
            "amount": "1000000",
            "max_quotas_allowed": "1"
        }
        )
        self.assertEqual(result.json, self.contact_not_found)

    def test_get_credit_line_error_contact(self):
        url = "/api/credit_line/client/{}"
        result = self.simulate_get(url.format(
            self.contact_id
        ), json={
            "product": "b3f5c7ac-3482-41f6-a997-e89f3e1a9726",
            "credit_line": "101000385134"
        }
        )
        self.assertEqual(result.json, self.contact_not_found)

    def test_update_credit_line_error_contact(self):
        url = "/api/credit_line/client/{}/product/{}"
        result = self.simulate_put(url.format(
            self.contact_id,
            self.product_id
        ), json={
            "payment_day": 20,
            "max_quotas_allowed": 1,
            "is_active": True,
            "amount_allowed": 900000,
            "base": 200000
        }
        )
        self.assertEqual(result.json, self.contact_not_found)

    def test_delete_credit_line_error_contact(self):
        url = "/api/credit_line/{}/client/{}"
        result = self.simulate_delete(url.format(
            self.credit_line_uid,
            self.contact_id
        )
        )
        self.assertEqual(result.json, self.contact_not_found)
