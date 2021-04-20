
from falcon import testing
from config import app as myapp

# Depending on your testing strategy and how your application
# manages state, you may be able to broaden the fixture scope
# beyond the default 'function' scope used in this example.


class ApplicationTransitionCase(testing.TestCase):
    def setUp(self):
        super(ApplicationTransitionCase, self).setUp()
        self.app = myapp
        self.url = '/api/contacts/{}/disbursement/{}/change-state/{}'

        # TODO Create this data automatically, or mock response
        # TODO Change to run Without Vpn on
        self.contact_id = "123"
        self.disbursement_id = ""
        self.new_state = ""

class TestApplicationTransition(ApplicationTransitionCase):
    def test_get_error_contact(self):
        contact_not_found = {'code': 100, 'message': 'contact not found'}

        result = self.simulate_get(self.url.format(
            self.contact_id,
            self.disbursement_id,
            self.new_state
        )
        )
        self.assertEqual(result.json, contact_not_found)

    # TODO SET ERROS ANS SUCCESS CASES
