"""Build the same JSON snapshot without cloning large, already-JSON explanations."""
from pydantic_core import to_jsonable_python
from math import isfinite


def _json_value(value, memo):
    if type(value) is float and not isfinite(value):
        return None  # Match model_dump_json's default non-finite encoding.
    if value is None or type(value) in (str, int, float, bool):
        return value
    ident = id(value)
    if ident in memo:
        return memo[ident]
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        result = None
        for key, item in value.items():
            converted = _json_value(item, memo)
            if converted is not item:
                if result is None:
                    result = value.copy()
                result[key] = converted
        result = value if result is None else result
    elif isinstance(value, list):
        result = None
        for index, item in enumerate(value):
            converted = _json_value(item, memo)
            if converted is not item:
                if result is None:
                    result = value.copy()
                result[index] = converted
        result = value if result is None else result
    else:
        result = to_jsonable_python(value)
    memo[ident] = result
    return result


def forecast_snapshot(response):
    # Serialize model fields normally, including all dates/defaults/validators.
    # Explanations originate from our model code and mostly contain JSON-native
    # numbers/strings/containers. Share them until the existing DB JSON encoder
    # writes the snapshot, instead of expanding shared training history per week.
    snapshot = response.model_dump(mode='json', exclude={
        'ket_qua': {'__all__': {'ket_qua': {'__all__': {'giai_thich'}}}},
    })
    memo = {}
    for product, output in zip(response.ket_qua, snapshot['ket_qua']):
        for week, saved in zip(product.ket_qua, output['ket_qua']):
            saved['giai_thich'] = _json_value(week.giai_thich, memo)
    return _json_value(snapshot, memo)
