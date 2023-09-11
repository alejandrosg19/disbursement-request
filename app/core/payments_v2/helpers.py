
from app.core.common.helpers import get_base_records
from app.core.common.calculate_process import CalculateProcess
from app.core.common.infraestructure.queryset import ProductsQuerySet
from app.core.common.utils import get_now


def get_info_from_calculator(disbursement: dict, specific_date: str = None) -> object:
    """[summary]

    Args:
        disbursement (dict)
        payment_date (str): 2010-02-10

    Returns:
        Object calculator
    """

    params = {
        "contactId": disbursement["contact_id"],
        "productId": disbursement["product_id"],
    }
    contact, product, _ = get_base_records(params)
    calculations_config = ProductsQuerySet.get_calculation_config(
        product)

    calculate_instance = CalculateProcess(
        contact=contact,
        product=product,
        calculations_config=calculations_config,
        disbursement=disbursement,
        specific_date=specific_date if specific_date else get_now(
        ).split(" ")[0]
    )
    _ = calculate_instance.process()

    return calculate_instance
