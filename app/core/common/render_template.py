import os
import sys
import base64
from config import settings
from jinja2 import Environment, PackageLoader
# from PyQt5 import QtCore, QtWidgets, QtWebEngineWidgets


class RenderTemplate:
    def __init__(self, name_template):
        self.env = Environment(
            loader=PackageLoader(settings.TEMPLATES_FOLDER, 'templates')
        )
        self.template = self.env.get_template(name_template)
        self.app = QtWidgets.QApplication(sys.argv)
        self.page = QtWebEngineWidgets.QWebEnginePage()

    def render_template(self, data: dict):
        self.template_rendering = self.template.render(data)

    def save_as_html(self, name_html="my_new_html_file.html"):
        self.path_html = os.path.join(settings.STORAGE_FOLDER, name_html)
        with open(self.path_html, 'w') as f:
            f.write(self.template_rendering)

    def pdf_to_base64(self):
        encoded_string = None
        with open(self.pdf_path, "rb") as pdf_file:
            encoded_string = base64.b64encode(pdf_file.read())

        return encoded_string

    def html_to_pdf(self, name_pdf="my_new_pdf_file.pdf"):
        self.pdf_path = os.path.join(settings.STORAGE_FOLDER, name_pdf)
        self.page.pdfPrintingFinished.connect(self.handle_print_finished)
        self.page.loadFinished.connect(self.handle_load_finished)
        self.page.load(QtCore.QUrl.fromLocalFile(self.path_html))
        self.app.exec_()

    def handle_print_finished(self, filename, status):
        QtWidgets.QApplication.quit()

    def handle_load_finished(self, status):
        if status:
            self.page.printToPdf(self.pdf_path)
        else:
            QtWidgets.QApplication.quit()
