
from falcon import testing
from config import app as myapp

# Depending on your testing strategy and how your application
# manages state, you may be able to broaden the fixture scope
# beyond the default 'function' scope used in this example.


class InitApplicationCase(testing.TestCase):
    def setUp(self):
        super(InitApplicationCase, self).setUp()
        self.app = myapp
        self.contact_id = "111111111"
        self.disbursement_id = "111111"
        self.company_uid = "11111111"
        self.disbursement_state = "disbursement-request-paid"

        self.contact_not_found = {'code': 100, 'message': 'contact not found'}
        self.company_not_found = {'code': 404, 'message': 'company not found'}


class TestApplicationRoutes(InitApplicationCase):
    def test_disbursements_transitions_get_error_contact(self):
        new_state = "1"
        url = "/api/contacts/{}/disbursement/{}/change-state/{}"

        result = self.simulate_get(url.format(
            self.contact_id,
            self.disbursement_id,
            new_state), json={
            "startDate": "2020-07-19"
        }
        )
        self.assertEqual(result.json, self.contact_not_found)

    def test_get_payments_error_contact(self):
        url = "/api/contacts/{}/disbursements/payments"

        result = self.simulate_get(url.format(
            self.contact_id)
        )
        self.assertEqual(result.json, self.contact_not_found)

    def test_save_bank_info_error_contact(self):
        url = "/api/contacts/{}/disbursement/{}/bank-info"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.disbursement_id
        ), json={
            "bank_name": "a",
            "account_type": "",
            "account_num": "ac"
        }

        )
        self.assertEqual(result.json, self.contact_not_found)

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

    def test_forgive_error_contact(self):
        url = "/api/contacts/1{}/disbursement/{}/forgive"
        result = self.simulate_post(url.format(
            self.contact_id,
            self.disbursement_id
        ), json={}
        )
        self.assertEqual(result.json, self.contact_not_found)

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

    def test_get_disbursements_error_company(self):
        url = "/api/companies/{}/disbursements"
        result = self.simulate_get(url.format(
            self.contact_id,
            self.company_uid
        )
        )
        self.assertEqual(result.json, self.company_not_found)

    def test_get_disbursements_error_company(self):
        url = "/api/companies/{}/disbursements/states/{}"
        result = self.simulate_get(url.format(
            self.contact_id,
            self.disbursement_state
        )
        )
        self.assertEqual(result.json, self.company_not_found)
