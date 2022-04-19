import os
import io
import glob
import pdfkit
from uuid import UUID
from config import settings
from PyPDF2 import PdfFileMerger
from bson.objectid import ObjectId
# from reportlab.pdfgen import canvas
# from reportlab.lib.pagesizes import letter
from PyPDF2 import PdfFileWriter, PdfFileReader
from app.core.common.exceptions import NameOfHtmlNotFound
from app.core.common.render_template import RenderTemplate
from app.core.common.infraestructure.product_process import ProductProcess
from app.core.common.infraestructure.queryset import (
    ContactQuerySet,
    DisbursementQuerySet
)
from app.core.common.exceptions import (
    ProductNotFound,
    DisbursementNotFound,
    ContactNotFound
)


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
        contact_id = params['contactId']
        if validate_uuid4(contact_id):
            key = 'uuid'
        elif ObjectId.is_valid(params['contactId']):
            key = 'id'
            contact_id = ObjectId(params['contactId'])
        else:
            key = 'document'
            contact_id = str(contact_id)

        contact = ContactQuerySet.find({key: contact_id})
        if not contact:
            raise ContactNotFound(contact_id)
        contact['id'] = str(contact['id'])

    if 'productId' in params:
        product_id = str(params['productId'])
        key = 'uuid' if validate_uuid4(product_id) else 'uid'
        product = ProductProcess.find_or_get_from_api({key: product_id})

        if not product:
            raise ProductNotFound

    if 'disbursedId' in params:
        disbursed_id = str(params['disbursedId'])
        key = 'uuid' if validate_uuid4(disbursed_id) else 'uid'
        disbursement = DisbursementQuerySet.find({key: disbursed_id})
        if not disbursement:
            raise DisbursementNotFound

    return (contact, product, disbursement)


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
    templates: dict = {},
    base_template: str = None,
    footer: str = None,
    pdf_in_base64: bool = False):

    """
    Args:
        templates: {
            "template_name": data
        },
        base_template: "my_html.html",
        footer: { path: '', dimensions: ''}
        pdf_in_base64: True,
    Returns:

    """
    if not base_template:
        raise NameOfHtmlNotFound

    pdf_to_base64 = ""

    # Render y Generate HTMLS___________________
    for template, data in templates.items():
        render = RenderTemplate(base_template)
        render.render_template(data)
        render.save_as_html(template)

    # Getting dir from htmls____________________
    keys_templates = list(templates.keys())
    name_templates = keys_templates[0][1:]
    folder = "{}{}{}".format(
        settings.STORAGE_FOLDER,
        "/?",
        name_templates,
    )
    htmls = glob.glob(folder)

    options = {
        'page-size': 'A4',
        'margin-top': '0.75in',
        'margin-right': '0.75in',
        'margin-bottom': '100.75in',
        'margin-left': '0.75in',
    }

    path_to_delete = []
    for index, path_html in enumerate(htmls):
        # Generating PDFs___________________________
        output_pdf_partial = "{}{}{}{}{}".format(
            settings.STORAGE_FOLDER,
            "/",
            index,
            name_templates.replace(".html", ""),
            ".pdf")

        pdfkit.from_file(path_html, output_pdf_partial, options=options)

        # Add partial files to delete
        path_to_delete.append(path_html)
        path_to_delete.append(output_pdf_partial)

        if not footer:
            continue

        # ADD footer ---------------------------------------------------------
        footer_path = footer.get('path')
        footer_dimensions = footer.get('dimensions')
        packet = io.BytesIO()
        # create a new PDF with Reportlab
        can = "canvas.Canvas(packet, pagesize=letter)"
        x, y, width, height = footer_dimensions

        can.drawImage(footer_path, x, y, width, height)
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
        output_pdf = "{}/{}{}.pdf".format(
            settings.STORAGE_FOLDER,
            index,
            name_templates)

        path_to_delete.append(output_pdf)

        outputStream = open(output_pdf, "wb")
        output.write(outputStream)
        outputStream.close()

    # Merging PDFS_______________________________
    folder_pdf = "{}{}".format(
        folder if footer else folder.replace(".html", ""),
        ".pdf"
    )
    pdfs = glob.glob(folder_pdf)
    pdfs.sort()
    output_pdf = "{}{}{}{}".format(
        settings.STORAGE_FOLDER,
        "/",
        name_templates[1:],
        ".pdf")

    merger = PdfFileMerger()
    for pdf in pdfs:
        merger.append(open(pdf, 'rb'))

    with open(output_pdf, 'wb') as salida:
        merger.write(salida)

    # PDF to base_64______________________________
    if pdf_in_base64:
        pdf_to_base64 = render.pdf_to_base64(output_pdf)

    # Delete partial files
    path_to_delete.extend(pdfs)
    for path_del in path_to_delete:
        if os.path.exists(path_del):
            os.remove(path_del)

    return (output_pdf, pdf_to_base64) if pdf_to_base64 else output_pdf
