import ast
from constants_and_utils.utils.helpers import recursive_get


def update_data_map(data_to_map, vars_data, context, default="-"):

    def process_data(data_to_map, vars_data):
        data_to_map_str = str(data_to_map)
        for key, val in vars_data.items():
            data_to_map_str = data_to_map_str.replace(
                "{" + key + "}", str(val))
        return ast.literal_eval(data_to_map_str)

    def map_inital_vars(vars_data, default):
        for key, value in vars_data.items():
            data = recursive_get(context, value, default=default)
            if isinstance(data, (int, float)):
                data = '{:,.0f}'.format(data).replace(',', '.')
            vars_data[key] = data
        return vars_data

    vars_data = map_inital_vars(vars_data, default)
    processed_data_to_map = process_data(data_to_map, vars_data)
    return processed_data_to_map
