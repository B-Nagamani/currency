currency_metadata = {
    'local': {
        'datatype': 'object',
        'format': r'^[A-Z]{6}$',
        'primary_key_part': True
    },
    'currency_value': {
        'datatype': 'float64',
        'format': r'^(0|[1-9]\d*)(\.\d{1,6})?$'
    },
    'base': {
        'datatype': 'object',
        'format': r'^[A-Z]{3}$'
    },
    'timestamp': {
        'datatype': 'object',  
        'format': r'^(19|20)\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]) (?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d$',
        'primary_key_part':True
    }
}




