
import os
import pdfkit
import base64
from config import settings
from jinja2 import Environment, PackageLoader


class RenderTemplate:
    def __init__(self, name_template):
        self.env = Environment(
            loader=PackageLoader(settings.TEMPLATES_FOLDER, 'templates')
        )
        self.template = self.env.get_template(name_template)

    def render_template(self, varibales: dict):
        self.template_rendering = self.template.render(varibales)

    def save_as_html(self, name_html="my_new_html_file.html"):
        self.path_html = os.path.join(settings.STORAGE_FOLDER, name_html)
        with open(self.path_html, 'w') as f:
            f.write(self.template_rendering)

    def html_to_pdf(self, name_pdf="my_new_html_file.pdf"):
        self.pdf_path = os.path.join(settings.STORAGE_FOLDER, name_pdf)
        pdfkit.from_file(self.path_html, self.pdf_path)

    def pdf_to_base64(self):
        encoded_string = None
        with open(self.pdf_path, "rb") as pdf_file:
            encoded_string = base64.b64encode(pdf_file.read())

        return encoded_string
