import os
import io
import math
import pdfkit
import uuid
from uuid import UUID
from config import settings
from PyPDF2 import PdfFileMerger
from bson.objectid import ObjectId
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from PyPDF2 import PdfFileWriter, PdfFileReader
from app.core.common.render_template import RenderTemplate
from constants_and_utils.utils.helpers import recursive_get
from app.core.common.enums import DisbursementStatus, VersionsCalculator
from app.core.common.infraestructure.product_process import ProductProcess
from app.core.common.exceptions import (
    CreditLineNotFound,
    NameOfHtmlNotFound,
    PaymentNotProcessedForInactiveDisbursements
)
from app.core.common.infraestructure.queryset import (
    ContactQuerySet,
    CreditLinesQuerySet,
    DisbursementQuerySet
)
from app.core.common.exceptions import (
    ProductNotFound,
    DisbursementNotFound,
    ContactNotFound
)
from app.core.common.utils import date_with_milliseconds, get_now

MEASURING_IN = '0.75in'


def get_contact(contact_id) -> dict:
    if validate_uuid4(contact_id):
        key = 'uuid'
    elif ObjectId.is_valid(contact_id):
        key = 'id'
        contact_id = ObjectId(contact_id)
    else:
        key = 'document'
        contact_id = str(contact_id)

    contact = ContactQuerySet.find({key: contact_id})

    if not contact:
        raise ContactNotFound(contact_id)

    contact['id'] = str(contact['id'])

    return contact


def get_product(product_id) -> object:
    key = 'uuid' if validate_uuid4(product_id) else 'uid'
    product = ProductProcess.find_or_get_from_api({key: product_id})

    if not product:
        raise ProductNotFound

    return product


def get_disbursement(disbursed_id) -> object:
    key = 'uuid' if validate_uuid4(disbursed_id) else 'uid'

    disbursement = DisbursementQuerySet.find({key: disbursed_id})

    if not disbursement:
        raise DisbursementNotFound

    return disbursement


def get_base_records(params) -> tuple:
    """
    Args:
        params (dict): Example
            ::
                {
                    'contactId': {}
                    'productId': {}
                    'disbursedId': {}
                }
    Returns:
        (contact, product, disbursement) or error not found
    """
    contact = None
    product = None
    disbursement = None

    if 'contactId' in params:
        contact = get_contact(params['contactId'])

    if 'productId' in params:
        product = get_product(str(params['productId']))

    if 'disbursedId' in params:
        disbursement = get_disbursement(str(params['disbursedId']))

    return contact, product, disbursement


def validate_uuid4(uuid_string):
    try:
        UUID(uuid_string, version=4)
    except ValueError:
        return False
    return True


def validate_keys_in_dict(dictionary, list_keys, format_data=False, optional_keys=[]):
    erros = []
    data = {}

    for key in list_keys:
        if key not in dictionary:
            erros.append(key)

        elif format_data:
            data[key] = dictionary[key]

    for key in optional_keys:
        if key in dictionary:
            data[key] = dictionary[key]

    return erros, data


def html_to_pdf(
        data_render: dict = None,
        base_template: str = None,
        name_final_pdf_file=None,
        footer_file=None,
        footer_coordinates=None,
        conf_pages=None,
        disbursement=None,
        base_template_other_pages=None,
        key_iterate=None,
        pdf_in_base64=False
):
    """_summary_

    Args:
        data_render (dict, optional): {"custom": "123"}.
        base_template (str, optional): "my_html.html".
        name_final_pdf_file (_type_, optional): "ending_name_pdf".
        footer_file (_type_, optional): "my_footer.html"
        footer_coordinates (_type_, optional): "(22,45,23,25)"
        conf_pages (_type_, optional): {"items_principal_page": 12, "items_per_page": 12}
        disbursement (_type_, optional): disbursement
        base_template_other_pages (_type_, optional): "my_other_html.html"
        key_iterate (_type_, optional): "payments".
        pdf_in_base64 (bool, optional): True

    Raises:
        output_final_pdf
    """
    pdf_to_base64 = ""
    if not base_template:
        raise NameOfHtmlNotFound

    # Render y Generate HTMLS___________________
    data_iterate = data_render.get(key_iterate, [])
    info_pages = calculate_items_per_page(conf_pages, len(data_iterate))

    pdfs_to_merge = []
    files_to_delete = []
    for page_render, query in info_pages.items():
        name_file_html = "extract_{}-{}{}.html".format(
            page_render,
            date_with_milliseconds().replace(' ', '_') + "_",
            disbursement
        )
        html_name = "{}{}{}".format(
            settings.STORAGE_FOLDER,
            "/",
            name_file_html,
        )
        data_render[key_iterate] = data_iterate[query[0]:query[1]]

        base_template = (
            base_template if int(
                page_render
            ) == 1 else base_template_other_pages)

        render = RenderTemplate(base_template)
        render.render_template(data_render)
        render.save_as_html(html_name)

        # Generating PDFs___________________________
        output_pdf_partial = html_name.replace(".html", ".pdf")

        options = {
            'page-size': 'A4',
            'margin-top': '0.2in',
            'margin-right': MEASURING_IN,
            'margin-bottom': MEASURING_IN,
            'margin-left': MEASURING_IN,
        }
        pdfkit.from_file(html_name, output_pdf_partial, options=options)

        # ADD footer -----------------------------------------------
        packet = io.BytesIO()
        # create a new PDF with Reportlab
        can = canvas.Canvas(packet, pagesize=letter)
        x, y, x1, y1 = footer_coordinates
        can.drawImage(footer_file, x, y, x1, y1)
        can.save()
        # move to the beginning of the StringIO buffer
        packet.seek(0)
        new_pdf = PdfFileReader(packet)
        # read your existing PDF
        existing_pdf = PdfFileReader(open(output_pdf_partial, "rb"))
        output = PdfFileWriter()
        # add the "watermark" (which is the new pdf) on the existing page
        page = existing_pdf.getPage(0)
        page.mergePage(new_pdf.getPage(0))
        output.addPage(page)
        # finally, write "output" to a real file
        output_pdf = "{}/{}_{}.pdf".format(
            settings.STORAGE_FOLDER,
            page_render,
            name_final_pdf_file)

        output_stream = open(output_pdf, "wb")
        output.write(output_stream)
        output_stream.close()

        files_to_delete.extend([html_name, output_pdf_partial, output_pdf])
        pdfs_to_merge.append(output_pdf)

    # Merge Files
    output_final_pdf = "{}/{}.pdf".format(
        settings.STORAGE_FOLDER,
        name_final_pdf_file)

    merger = PdfFileMerger()
    for pdf in pdfs_to_merge:
        merger.append(open(pdf, 'rb'))

    with open(output_final_pdf, 'wb') as out:
        merger.write(out)

    # PDF to base_64______________________________
    if pdf_in_base64:
        pdf_to_base64 = render.pdf_to_base64(output_final_pdf)

    for path_del in files_to_delete:
        if os.path.exists(path_del):
            os.remove(path_del)

    return (output_final_pdf, pdf_to_base64) if pdf_to_base64 else output_final_pdf


def calculate_items_per_page(conf_pages, num_items) -> dict:
    """_summary_

    Args:
        conf_pages (_type_): items_principal_page
        num_items (_type_): items_per_page

    Returns:
        dict:
            {
                "1": (0, 2),
                "2": (3, 5)
            }
    """
    items_per_page = conf_pages.get("items_per_page", 100)
    items_principal_page = conf_pages.get("items_principal_page", 100)

    total_items_with_out_principal_page = num_items - items_principal_page

    query_per_page = {
        "1": (0, items_principal_page)
    }

    if total_items_with_out_principal_page <= 0:
        return query_per_page

    pages = math.ceil(
        float(total_items_with_out_principal_page) / items_per_page)

    init_page = 2
    page_from = items_principal_page
    page_to = items_principal_page  # NOSONAR

    for _ in range(0, pages):
        page = str(init_page)
        if page not in query_per_page:
            query_per_page.update(
                {page: (page_from, page_from + items_per_page)})
        init_page += 1

        page_from += items_per_page
        page_to += items_per_page  # NOSONAR
    return query_per_page


def get_data_for_line(credit_line_id):
    query_credit_line = {
        "uid": credit_line_id
    }
    if ObjectId.is_valid(credit_line_id):
        query_credit_line = {"id": ObjectId(
            credit_line_id
        )}

    credit_line = CreditLinesQuerySet.find(query_credit_line)
    if not credit_line:
        raise CreditLineNotFound

    query_disbursements = {
        "credit_line_id": str(credit_line.id),
        "flow_state": DisbursementStatus.DISBURSED.value,
        "is_active": True
    }
    disbursements = DisbursementQuerySet.find_all(
        query_disbursements
    )

    if not disbursements:
        raise PaymentNotProcessedForInactiveDisbursements

    return credit_line, disbursements


def format_quotas_calculator(quota: dict, number: int, init_date: str) -> dict:

    items = quota.get("items", {})
    single_quota = {
        'uuid': str(uuid.uuid4()),
        'quota_number': number,
        'raw_object': quota,
        'charges': {},
        'start_date': init_date,
        'payment_date': quota["payment_date"],
        'expire_date': quota["expire_date"],
        'cut_day': quota.get("init_payment_date", None),
        'difference_day': quota["difference_day"],
        'is_late': None,
        'late_till': None,
        'deleted_at': None
    }
    quota_value = quota.get("quota_value", None)
    total_quota_value = quota.get("total_quota_value", None)
    single_quota["charges"]["cuota"] = quota_value

    if total_quota_value:
        single_quota["charges"]["cuota"] = total_quota_value

    capital = items["capital"]
    single_quota["charges"]["capital"] = capital["value"]

    # load charges simulator
    capital_charges = items["capital"]["charges"]
    single_quota["charges_taxes"] = {
        "tax_value": 0
    }
    for name_charge, value_charge in capital_charges.items():
        single_quota["charges"][name_charge] = value_charge["total"]
        single_quota["charges_taxes"]["tax_value"] += value_charge.get(
            "tax_value", 0)
    return single_quota


def get_active_nearest_future_quote(quotas: list, date: str = False) -> dict:
    """_summary_

    Args:
        get nearest active future installment,
        if all are paid return the first

        quotas (list): _description_
        date (str, optional): _description_. Defaults to False.

    Returns:
        dict:   {
            "uuid": "cbfbf55c-a758-4893-94cc-f3986256a275",
            "quota_number": 1,
            "is_late": "None",
            "late_till": "None",
            "deleted_at": "None"
            ....
        },
    """
    if not quotas:
        return {}

    if not date:
        date = get_now(True)

    quota_to_return = quotas[0]
    for quota in quotas:
        key = "cut_day" if quota.get(
            "cut_day", None) else "payment_date"
        cond_1 = quota[key] >= date
        cond_2 = quota.get("updated_at", None)
        cond_3 = quota.get("is_late") in [None, 0]
        if cond_1 and not cond_2 and cond_3:
            return quota
    return quota_to_return


def get_calculator_version(disbursements: list) -> str:
    version_calculator = VersionsCalculator.DEFAULT.value

    for app in disbursements:
        version_calculator = recursive_get(
            app["calculator_config"],
            settings.CALCULATOR_VERSION_PATH,
            default=VersionsCalculator.DEFAULT.value
        )

    return version_calculator


def get_value_charges(quota: list, taxes_to_find: list) -> dict:
    charges = quota.get("items", {}).get("capital", {}).get("charges", {})
    data_return = {}
    for _, charge_info in charges.items():
        for tax in taxes_to_find:
            if tax in charge_info:
                if tax not in data_return:
                    data_return[tax] = 0
                data_return[tax] += charge_info[tax]
    return data_return
