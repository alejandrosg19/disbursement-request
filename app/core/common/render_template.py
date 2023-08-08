import os
import base64
from config import settings
from jinja2 import Environment, PackageLoader, select_autoescape


class RenderTemplate:
    def __init__(self, name_template):
        self.env = Environment(
            loader=PackageLoader(settings.TEMPLATES_FOLDER, 'templates'),
            autoescape=select_autoescape(['html', 'xml'])
        )
        self.template = self.env.get_template(name_template)

    def render_template(self, data: dict):
        self.template_rendering = self.template.render(data)

    def save_as_html(self, name_html="my_new_html_file.html"):
        self.path_html = os.path.join(settings.STORAGE_FOLDER, name_html)
        with open(self.path_html, 'w') as f:
            f.write(self.template_rendering)

    def pdf_to_base64(self, path):
        encoded_string = None
        with open(path, "rb") as pdf_file:
            encoded_string = base64.b64encode(pdf_file.read())

        return encoded_string
