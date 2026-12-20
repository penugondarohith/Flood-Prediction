def describe_missing(row):
    missing = [column for column, value in row.items() if value is None or value == ""]
    return missing
