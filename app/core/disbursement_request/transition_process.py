from app.core.common.utils import get_now
import importlib
from config import settings
from app.core.common.infraestructure.queryset import DisbursementQuerySet
from app.core.disbursement_request.exceptions import IncorrectState


class TransitionProcess:
    def __init__(self, **args):
        self.disbursement = args.get('disbursement')
        self.data = args.get('data', {})
        self.product = args.get('product')
        self.transitions = args.get('transitions')
        self.params = args.get('params')

    def run(self):
        self._current_states_validation()
        disbursement_current_state = self.disbursement['flow_state']
        disbursement_next_state = self.params['state']
        disbursement_id = self.disbursement['id']
        state_from_to = self.transitions[
            disbursement_current_state]['to'][disbursement_next_state]
        if 'before' in state_from_to and 'actions' in state_from_to['before']:
            self._execute_actions(state_from_to['before']['actions'])

        update_result = self._update_state(disbursement_id,  # NOSONAR
                                           disbursement_next_state)

        if 'after' in state_from_to and 'actions' in state_from_to['after']:
            self._execute_actions(state_from_to['after']['actions'])

        if self.disbursement['contact_id'] != '0':
            self._execute_actions({'update_data_redis': []})

        update_result = self.disbursement
        return update_result

    def _execute_actions(self, actions):
        if actions:
            for action, params in actions.items():
                self.data['action'] = self.params.get('state', None)
                module_instance = self._get_module(action)
                self.disbursement = module_instance.run(
                    disbursement=self.disbursement,
                    data=self.data,
                    product=self.product,
                    params=params
                )

    def _get_module(self, action):
        service_location = settings.DISBURSEMENTS_COMPONENTS.format(action)
        module = importlib.import_module(service_location)
        return getattr(module, 'Service')

    def _update_state(self, record_id, state):
        dict_to_update = {}
        keys_allowed = ["days_late", "closed_at", "is_active"]
        reason = '' if 'reason' not in self.data else self.data['reason']
        record = {
            'id': record_id
        }

        for key in keys_allowed:
            if key in self.data:
                dict_to_update[key] = self.data[key]

        data_to_update = {
            'flow_state': state,
            'flow_state_reason': reason,
            'updated_at': get_now(),
        }
        if dict_to_update:
            data_to_update.update(dict_to_update)

        record = DisbursementQuerySet.update(record, data_to_update)
        return record

    def _current_states_validation(self):
        disbursement_id = self.disbursement['id']
        disbursement_current_state = self.disbursement['flow_state']
        if disbursement_current_state not in self.transitions:
            raise IncorrectState(
                f"the current state {disbursement_current_state} "
                f"for the disbursement {disbursement_id} can "
                "not be found in the 'from' state")

        disbursement_next_state = self.params['state']
        transition_to = self.transitions[disbursement_current_state]['to']
        if disbursement_next_state not in transition_to:
            raise IncorrectState(
                f"Disbursement {disbursement_id} "
                f"has no transition to {disbursement_next_state}")
