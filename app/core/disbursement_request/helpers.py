import re
import math
import datetime
from os import environ
from operator import itemgetter
from config.settings import AWS
from config import settings, logger
from app.core.common.helpers import html_to_pdf
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.calculate_process import CalculateProcess
from app.core.common.utils import delete_keys, format_mongo_object
from app.core.common.infraestructure.queryset import TemplateQuerySet
from app.core.disbursement_request.exceptions import IncorrectDateFormat
from app.core.common.enums import (
    CreditLineStatus,
    DisbursementStatus,
    NotifyTemplatesName
)
from app.core.common.infraestructure.queryset import (
    CreditRequestQuerySet,
    DisbursementQuerySet,
    CreditLinesQuerySet,
    ProductsQuerySet
)
from app.core.common.infraestructure.s3_service_provider import (
    S3ServiceProvider
)
from app.core.common.utils import (
    get_now, short_date,
    meta_date,
    date_with_milliseconds,
    format_value
)


def get_capital_paid(payments: list) -> float:
    capital_paid = 0
    if payments:
        capital_paid = sum(float(pay['capital']) for pay in payments)
    return capital_paid


def get_capital_paid_from_calc(amortized_payments: list) -> float:
    capital_paid = 0
    if amortized_payments:
        capital_paid = sum(float(pay.get('capital', 0).get('cascade', 0))
                           for pay in amortized_payments.values())
    return capital_paid


def check_ordinary_or_rotative_credit(allow_capital_reuse: bool,
                                      balance: float,
                                      amount_enabled: float,
                                      update_credit_line: dict,
                                      action: str = None
                                      ) -> dict:
    """[summary]

    Args:
        allow_capital_reuse (bool): [rotary credit or not]
        balance (float): [credit balance]
        amount_enabled (float): [enabled amount of the line]
        update_credit_line (dict): [information to update the line]

    Returns:
        dict: [information to update the line]
    """

    if allow_capital_reuse:
        update_credit_line['amount_enabled'] = math.ceil(amount_enabled)
    elif balance < 2:
        update_credit_line['state'] = (CreditLineStatus.REJECTED.value
                                       if action == DisbursementStatus.REJECTED.value
                                       else CreditLineStatus.PAID.value)
        update_credit_line['is_active'] = False

    return update_credit_line


def validate_format_date(date_string):
    len_data = len(date_string.split("-"))
    try:
        if len_data == 2:
            datetime.datetime.strptime(date_string, "%Y-%m")
        elif len_data == 3:
            datetime.datetime.strptime(date_string, "%Y-%m-%d")
        else:
            raise IncorrectDateFormat(date_string)
    except ValueError:
        raise IncorrectDateFormat(date_string)


def add_last_day(date: str, day: str):
    if len(date.split("-")) == 2:
        return "{}-{}".format(date, day)
    return date


def rename_and_add_key_in_list_of_dict(
        items: list,
        old_key: str,
        new_key: str,
        add_new_key: dict) -> list:

    name_new_key = list(add_new_key.keys())[0]
    value_new_value = list(add_new_key.values())[0]

    for item in items:
        if old_key in item:
            item[new_key] = item.pop(old_key)

        if add_new_key:
            item[name_new_key] = value_new_value

    return items


def format_product_name(product_name: str):
    product_name = product_name.lower()

    if "aliatu" in product_name:
        return "aliatu"

    if "plurall" in product_name:
        return "plurall"

    return product_name


def get_quotas_late(quotas: dict):
    quotas_late = []
    count_quotas_late = 0
    for quota in quotas:
        if quota.get("is_late", None) == 1:
            quotas_late.append(quota)
            count_quotas_late += 1

    return count_quotas_late, quotas_late


def validate_of_fields_to_delete(data: dict, product: dict, name_default_config: str) -> dict:
    if not isinstance(product, dict):
        product = format_mongo_object(product)

    keys_to_delete = product.get('config_fields_to_omit', {})

    if not keys_to_delete:
        keys_to_delete = settings.DEFAULT_FIELDS_TO_DELETE

    keys_to_delete = recursive_get(keys_to_delete, name_default_config)

    return delete_keys(data, keys_to_delete)


class Paginator:
    def __init__(self,
                 object_list: list,
                 per_page: int,
                 order_by: str = "date",
                 reversed_order: bool = False
                 ):

        self.object_list = object_list
        self.reverse_order = reversed_order
        self._sort_list(order_by)

        self.per_page = int(per_page)

        self.orphans = 0
        self.allow_empty_first_page = True

    def validate_number(self, number):
        """Validate the given 1-based page number."""
        return number

    def get_page(self, number):
        """Return a Page object for the given 1-based page number."""
        number = self.validate_number(number)
        bottom = (number - 1) * self.per_page
        top = bottom + self.per_page
        if top + self.orphans >= self.count():
            top = self.count()

        return self.object_list[bottom:top]

    def count(self):
        """Return the total number of objects, across all pages."""
        return len(self.object_list)

    def num_pages(self):
        """Return the total number of pages."""
        if self.count == 0 and not self.allow_empty_first_page:
            return 0
        hits = max(1, self.count() - self.orphans)
        return math.ceil(hits / self.per_page)

    def _sort_list(self, order_by: str):
        if order_by:
            self.object_list = sorted(
                self.object_list, key=itemgetter(order_by),
                reverse=self.reverse_order)


class BuildNotifiactionInformation:

    @staticmethod
    def email_successful_purchase(**kwargs):
        """[summary]
            kwargs: {
                "disbursement" : dict
                "extra_information": dict

            }
        """
        contact = kwargs.get('extra_information', {}).get('contact', {})
        product = kwargs.get('extra_information', {}).get('product', {})
        disbursement = kwargs.get('disbursement', {})
        credit_line = CreditLinesQuerySet.find(
            {'id': disbursement['credit_line_id']})

        calculations_config = ProductsQuerySet.get_calculation_config(product)
        calculate_instance = CalculateProcess(
            contact=contact,
            product=product,
            calculations_config=calculations_config,
            disbursement=disbursement,
            specific_date=get_now(True)
        )

        _ = calculate_instance.process()
        payment_plan = calculate_instance.payment_plan()
        contact = BuildNotifiactionInformation.get_info_contact(
            credit_line.credit_request_id)

        data_template = {
            "customer": {
                "name": contact.get('name', ''),
                "documentNumber": contact.get('identifier', ''),
                "cellphone": contact.get('phone', ''),
                "address": contact.get('address', '')
            },
            "product": {
                "name": product.name,
                "creditId": credit_line.uid,
                "disbursementNumber": disbursement.get('uid', ''),
                "disbursedAmount": format_value(
                    disbursement.get('principal', '')),
                "installmentsNumber": disbursement.get('periods', ''),
                "disbursedDate": short_date(disbursement.get(
                    'plan_start_date', '').replace('-', '/'))
            },
            "expedition_date": get_now()[0:10].replace('-', '/')
        }

        initial_quota = 0
        total_payments = []

        product_name = format_product_name(product.company.get('name', ''))
        prefix = recursive_get(
            settings.TEMPLATES, 'pdf_name_{}.name'.format(
                product_name))

        name_file = "{}{}{}".format(
            prefix,
            date_with_milliseconds().replace(' ', '_') + "_",
            disbursement['uuid']
        )

        for payment in payment_plan.values():
            data_payment_plan = payment.get('paymentplan', {})
            data_payment = {
                "feeDate": payment.get('daypay').get('date', '').replace('-', '/'),
                "capitalBond": format_value(
                    data_payment_plan.get('capital', '')),
                "interest": format_value(data_payment_plan.get('interes', '')),
                "insurance": format_value(data_payment_plan.get('seguro', '')),
                "totalFee": format_value(data_payment_plan.get('cuota', ''))
            }

            total_payments.append(data_payment)

        data_template["payments"] = total_payments
        data_template["initial_quota"] = (
            1 if initial_quota == 0 else initial_quota + 1)

        # __________________________________________________________
        base_template = recursive_get(
            settings.TEMPLATES, "plan_pagos_{}".format(product_name.lower()))
        base_template_other_pages = recursive_get(
            settings.TEMPLATES, "other_pages_plan_pagos_{}".format(product_name.lower()))

        footer_info = recursive_get(
            settings.TEMPLATES, 'footer_{}'.format(
                product_name.lower()))

        footer_file = "{}/{}".format(settings.TEMPLATE_FOLDER_PATH,
                                     footer_info.get("file"))

        conf_pages = recursive_get(
            settings.TEMPLATES, 'pages_{}'.format(
                product_name.lower()))

        footer_coordinates = footer_info.get("coordinates", None)

        file_path, pdf_to_base64 = html_to_pdf(
            data_render=data_template,
            base_template=base_template,
            name_final_pdf_file=name_file,
            footer_file=footer_file,
            footer_coordinates=footer_coordinates,
            conf_pages=conf_pages,
            disbursement=disbursement['uuid'],
            base_template_other_pages=base_template_other_pages,
            key_iterate="payments",
            pdf_in_base64=True
        )

        # Send PDF by AWS ________________________________________________
        file = (f"payments_plan/{meta_date()}/{disbursement.get('uuid')}.pdf")
        bucket = AWS['payment_bucket']
        S3ServiceProvider.put_file(file_path, file, bucket)

        # Update disbursement _____________________________________________
        key_payments_plan = disbursement.get('payments_plan', [])
        key_payments_plan.append({'link': file, 'date': get_now()})
        DisbursementQuerySet.update(
            {'uuid': disbursement['uuid']},
            {'payments_plan': key_payments_plan})

        return {
            'slug': environ.get("SLUG_SUCCESSFUL_DISBURSEMENT",
                                "aliatu-desembolso-exitoso"),
            'name': contact.get('name', ''),
            'email': contact.get('email', ''),
            "data_to_send": {
                "nombre": contact.get('name', ''),
                "snipett": ("Es momento de "
                            "cumplir tus proyectos."
                            "Tu desembolso está listo."),
                "file_base64": pdf_to_base64,
                "file_name": "plan_pagos.pdf",
            }
        }

    @staticmethod
    def email_successful_purchases(**kwargs):
        """[summary]
            kwargs: {
                "disbursement" : dict
                "extra_information": dict

            }
        """
        contact = kwargs.get('extra_information', {}).get('contact', {})
        disbursement = kwargs.get('disbursement', {})
        credit_line = CreditLinesQuerySet.find({
            'id': disbursement['credit_line_id']
        })
        hook = ""
        if credit_line:
            credit_request = CreditRequestQuerySet.find({
                "code": credit_line.credit_request_id
            })
            if credit_request:
                credit_request = format_mongo_object(credit_request)
                hook = credit_request.get(
                    "form_process", {}).get("credit", {}).get("hook", "")
                contact = BuildNotifiactionInformation.get_info_contact(
                    credit_line.credit_request_id)

        product = ProductsQuerySet.find({
            "uuid": disbursement["product_id"]
        })
        name = contact.get('name', '')
        snipett = "El dinero ya está en tu cuenta bancaria"
        return {
            'slug': environ.get("SLUG_SUCCESSFUL_PURCHASES",
                                "waldos-motos-compra-exitosa"),
            'name': name,
            'email': contact.get('email', ''),
            'email_subject': f"{name}, el desembolso de tu crédito ¡ha sido exitoso!",
            "data_to_send": {
                "nombre": name,
                "name_store": disbursement.get("meta_info", {}).get("store", ""),
                "date_time": disbursement.get("created_at", "").split(" ")[0],
                "credit_amount": disbursement.get("original_principal", ""),
                "down_payment_amount": hook,
                "product_name": product.company.get('name', ''),
                "snipett": snipett
            }
        }

    @staticmethod
    def email_failed_purchase(**kwargs):
        """[summary]
            kwargs: {
                "disbursement" : dict
                "extra_information": dict

            }
        """
        disbursement = kwargs.get('disbursement', {})
        credit_line = CreditLinesQuerySet.find(
            {'id': disbursement['credit_line_id']})

        contact = BuildNotifiactionInformation.get_info_contact(
            credit_line.credit_request_id)
        name = contact.get('name', '')
        return {
            'slug': environ.get("SLUG_FAILED_DISBURSEMENT",
                                "aliatu-desembolso-fallido-alianza"),
            'name': name,
            'email_subject': f"{name}, El desembolso de tu crédito fue fallido",
            'email': contact.get('email', ''),
            "data_to_send": {
                "nombre": name,
                "snipett": "Te invitamos a conocer las posibles razones",
            }
        }

    @staticmethod
    def email_disbursement_in_process(**kwargs):
        """[summary]
            kwargs: {
                "disbursement" : dict
                "extra_information": dict

            }
        """
        disbursement = kwargs.get('disbursement', None)
        product = kwargs.get('extra_information', {}).get('product', {})

        if not isinstance(product, dict):
            product = format_mongo_object(product)

        credit_line = CreditLinesQuerySet.find(
            {'id': disbursement['credit_line_id']})

        disbursement = DisbursementQuerySet.find(
            {'uuid': disbursement["uuid"]}
        )
        contact = BuildNotifiactionInformation.get_info_contact(
            credit_line.credit_request_id)

        info_bank = {}
        masked_destination_account_num = ""

        if disbursement.contact_bank:
            info_bank = disbursement["contact_bank"]
            destination_account_num = str(info_bank.get(
                "destination_account_num", ""))
            masked_destination_account_num = '*' * (len(
                destination_account_num) - 4
            ) + destination_account_num[-4:]

        name = contact.get('name', '')
        snipett = "Muy pronto lo recibirás"
        return {
            'slug': environ.get("SLUG_IN_PROCESS_DISBURSEMENT",
                                "aliatu-tu-desembolso-esta-en-proceso"),
            'name': name,
            'email': contact.get('email', ''),
            'email_subject': f"{name}, ¡Tu dinero va en camino!",
            "data_to_send": {
                "monto_solicitado": disbursement["original_principal"],
                "cuotas": disbursement["periods"],
                "nombre": name,
                "nombre_banco": info_bank.get("destination_bank_name", "-"),
                "tipo_cuenta": info_bank.get("destination_account_type", "-"),
                "numero_cuenta": masked_destination_account_num,
                "snipett": snipett,
                "nombre_credito": product.get('name', ''),
                "nombre_alianza": product.get('alliance', {}).get("name", "")
            }
        }

    @staticmethod
    def email_credit_line_created(**kwargs):
        """[summary]
            kwargs: {
                "disbursement" : dict
                "extra_information": dict

            }
        """
        credit_line = kwargs.get('credit_line', None)
        credit_line = CreditLinesQuerySet.find({"uid": credit_line["uid"]})
        contact = BuildNotifiactionInformation.get_info_contact(
            credit_line["credit_request_id"])
        credit_request = CreditRequestQuerySet.find({
            "code": credit_line["credit_request_id"]})

        name = contact.get('name', '')
        credit_line_amount = float(credit_line["base"])
        hook = float(credit_request["approve_amount"].get("hook", 0))
        pay = float(credit_request["approve_amount"].get("pay", 0))
        motorcycle = recursive_get(
            credit_request["approve_amount"],
            'motorcycle',
            default="-"
        )
        return {
            'slug': environ.get("SLUG_CREDIT_LINE_CREATED",
                                "credito-listo-para-uso"),
            'name': name,
            'email': contact.get('email', ''),
            'email_subject': f"{name}, tienes listo el crédito para tu moto 🤩",
            "data_to_send": {
                "name": name,
                "motorcycle": motorcycle,
                "capital": '{:,.0f}'.format(credit_line_amount).replace(',', '.'),
                "hook": f"{hook:.2f}",
                "periods": credit_line["max_quotas_allowed"],
                "quota": f"{pay:.2f}",
                "snippet": "Corre a pagar tu anticipo. Pronto estarás rodando en tu nueva moto.",
            }
        }

    @staticmethod
    def email_partial_refund(**kwargs):
        """[summary]
            kwargs: {
                "disbursement" : dict
                "extra_information": dict

            }
        """
        contact = kwargs.get('extra_information', {}).get('contact', {})
        disbursement = kwargs.get('disbursement', {})
        total_return = kwargs.get(
            'extra_information', {}).get('total_return', "")
        date = kwargs.get(
            'extra_information', {}).get('date_return', "")
        purchase_location = disbursement.get("meta_info", {}).get("store", "-")

        return {
            'slug': "detalle-devolucion-compra",
            'name': contact.get('first_name', ''),
            'email': contact.get('email', ''),
            "data_to_send": {
                "nombre": contact.get('first_name', ''),
                "cliente": contact.get('first_name', ''),
                "snipett": "Tu devolución de compra fue aprobada",
                "monto": total_return,
                "nombre_de_tienda": purchase_location,
                "hora_transaccion": date.split(" ")[1]
            }
        }

    @staticmethod
    def sms_successful_purchase(**kwargs):
        """[summary]
            kwargs: {
                "disbursement" : dict
                "extra_information": dict

            }
        """
        contact = kwargs.get('extra_information', {}).get('contact', {})
        product_secondary_name = kwargs.get(
            'extra_information', {}).get('product_secondary_name', "")

        disbursement = kwargs.get('disbursement', None)
        purchase_value = disbursement.get("original_principal")
        purchase_location = kwargs.get(
            'extra_information', {}).get('purchase_location', "")

        message = "¡Tu compra con {} en {} por {} a las {} fue exitosa!".format(
            product_secondary_name,
            purchase_location,
            purchase_value,
            disbursement.get("created_at")
        )
        return {
            'message': message,
            'phone_number': contact.get("phone", None),
        }

    @staticmethod
    def sms_full_refund(**kwargs):
        """[summary]
            kwargs: {
                "disbursement" : dict
                "extra_information": dict

            }
        """
        contact = kwargs.get('extra_information', {}).get('contact', {})
        product_secondary_name = kwargs.get(
            'extra_information', {}).get('product_secondary_name', "")

        disbursement = kwargs.get('disbursement', {})
        total_return = kwargs.get(
            'extra_information', {}).get('total_return', "")
        purchase_location = disbursement.get("meta_info", {}).get("store", "-")

        message = "¡Tu devolución con {} en {} por {} a las {} fue exitosa!".format(
            product_secondary_name,
            purchase_location,
            total_return,
            disbursement.get("updated_at")
        )
        return {
            'message': message,
            'phone_number': contact.get("phone", None),
        }

    @staticmethod
    def email_quota_increase_approved(**kwargs):
        credit_line = kwargs.get('credit_line', None)
        product = ProductsQuerySet.find({"uuid": credit_line["product_id"]})

        contact = BuildNotifiactionInformation.get_info_contact(
            credit_line["credit_request_id"])

        name = contact.get('name', '')
        return {
            'slug': "aumento-de-cupo-aprobado",
            'name': name,
            'email': contact.get('email', ''),
            "data_to_send": {
                "client": name,
                'alliance': product['alliance'].get("name", ""),
                "type": kwargs.get('extra_information', {}).get('type_petition', ""),
                "name": kwargs.get('extra_information', {}).get('agent', ""),
                "view_request_link": kwargs.get('extra_information', {}).get('view_request_link', "#"),
                "current_quota": kwargs.get('extra_information', {}).get('old_amount', ""),
                "new_quota": kwargs.get('extra_information', {}).get('new_amount', "")
            }
        }

    @staticmethod
    def webhook_disbursement_state(**kwargs) -> dict:
        disbursement = kwargs.get('disbursement', {})
        extra_information_component = kwargs.get('component_information', {})

        credit_line = CreditLinesQuerySet.find(
            {'id': disbursement['credit_line_id']})

        return {
            "credit_line": credit_line.uid,
            "uid": disbursement["uid"],
            "state": extra_information_component.get("state", None),
            "url": extra_information_component.get("url", None),
        }

    @staticmethod
    def webhook_credit_line_creation(**kwargs) -> dict:
        extra_information = kwargs.get("extra_information", {})
        data_amounts = {}
        for key, info in extra_information.items():
            data_amounts = info.get("amounts", {})[0]

        extra_information[key]["amounts"] = data_amounts
        extra_information["url"] = kwargs.get(
            "component_information", {}).get("url", "")

        extra_information["uuid_product"] = extra_information.pop(key)

        return extra_information

    @staticmethod
    def success_payment_credit_line(**kwargs) -> dict:
        credit_line = kwargs.get('credit_line', {})
        product = ProductsQuerySet.find({"uuid": credit_line["product_id"]})
        product_name = product.company.get('name', '')
        contact = BuildNotifiactionInformation.get_info_contact(
            credit_line["credit_request_id"])
        name = contact.get("name", "")
        return {
            'slug': environ.get("SLUG_SUCCESS_PAYMENT",
                                "lineru-lite-pago-exitoso"),
            'name': name,
            'email': contact.get('email', ''),
            'email_subject': f"{name}, gracias por tu pago oportuno",
            "data_to_send": {
                "id_linea": credit_line["uid"],
                "nombre": name,
                "product_name": product_name,
                "snipett": "Cada pago se convierte en beneficios"
            }
        }

    @staticmethod
    def alert_profile_credit_create(**kwargs) -> dict:
        name_template = NotifyTemplatesName.CREDIT_READY_TO_USE.value

        credit_line = CreditLinesQuerySet.find(
            {'uid': kwargs['credit_line']["uid"]})
        contact = BuildNotifiactionInformation.get_info_contact(
            credit_line.credit_request_id)

        template = TemplateQuerySet.find({"name": name_template})
        if not template:
            logger.error(f"Template name {name_template} not found")
        data_to_send = template["data"]
        data_to_send["document_id"] = contact.get("identifier")
        data_to_send["notification"][
            "date"] = datetime.datetime.now().strftime("%d/%m/%YT%H:%M:%S")
        return data_to_send

    @staticmethod
    def billing_payment(**kwargs) -> dict:
        return kwargs

    @staticmethod
    def get_info_contact(code: str) -> dict:
        """_summary_

        Args:
            code (str): _description_

        Returns:
            dict: _description
        """
        print(code)
        credit_request = CreditRequestQuerySet.find({
            "code": code})

        if not credit_request or "contact" not in dir(credit_request):
            return {}

        contact = credit_request.contact
        if not contact:
            return {}

        addresses = contact.get("addresses", [])
        address = ""
        if addresses:
            address_1 = addresses[0].get("address_1", '')
            city = addresses[0].get("city", '')
            address = "{}, {}".format(city, address_1)

        return {
            "address": address,
            "identifier": (
                contact.get("indentifier", "") or contact.get(
                    "document_customer", "")),
            "phone": contact.get("phone", ""),
            "email": contact.get("email", ""),
            "name": contact.get("first_name", "")
        }


def calculate_charges_values(principal: float, config: dict) -> dict:
    """_summary_

    Args:
        principal (float): 1000
        config (dict): {
            "charge_1": {"value": "0.07+{principal}"},
            "fng_commission": {
                "pre_value": "0.07*{principal}",
                "value": "{pre_value}+(0.19*{pre_value})"
            }
        }
    Returns:
        dict: {'charge_1': 1000.07, 'fng_commission': 83.3}
    """
    response = {}
    for key, values in config.items():
        result = CalculateChargesValues(principal)
        value = result.extract_and_calculate(values)
        response[key] = value
    return response


class CalculateChargesValues:
    def __init__(self, principal: float) -> None:
        self.principal = principal
        self.value = None

    def extract_and_calculate(self, values: dict) -> int or float:
        """_summary_

        Args:
            values (dict): {
                    "pre_value": "0.07*{principal}",
                    "value": "{pre_value}+(0.19*{pre_value})"
                    }
        Returns:
            int or float: 83.3
        """
        for key, equation in values.items():
            result = self.make_operations(equation)
            setattr(self, key, result)
        return int(self.value)

    def make_operations(self, equation):
        placeholders = re.findall(r'\{(.*?)\}', equation)
        modified_data = equation
        for placeholder in placeholders:
            value = getattr(self, placeholder)
            modified_data = modified_data.replace(
                "{" + placeholder + "}", str(value))
        result = eval(modified_data)
        return result
