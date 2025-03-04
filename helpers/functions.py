def standard_response(status: str, message: str, data=None):
    """
    Standardized API response format.
    
    :param status: "success" or "error"
    :param message: Short message describing the result
    :param data: The actual payload (default is None)
    :return: Dictionary with formatted API response
    """
    return {
        "status": status,
        "message": message,
        "data": data
    }
