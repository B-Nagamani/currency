currency_metadata = {
    'timestamp': {
        'datatype': 'object',   # it's stored as string in CSV
        'format': r'^(19|20)\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]) (?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d$',  # YYYY-MM-DD HH:MM:SS
    },
    'base': {
        'datatype': 'object',   # 3-letter ISO currency code
        'format': r'^[A-Z]{3}$'
    },
    'local': {
        'datatype': 'object',   # concatenation of base + target currency, e.g., CADKGS
        'format': r'^[A-Z]{6,}$'  # 6 or more letters to handle cases like AEDUSD, CADJPY
    },
    'currency_value': {
        'datatype': 'float64',   # positive float with up to 6 decimals
        'format': r'^(0|[1-9]\d*)(\.\d{1,6})?$'
    }
}


