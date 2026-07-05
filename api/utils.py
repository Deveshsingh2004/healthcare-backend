from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Wrap DRF error responses in a consistent envelope.

    Produces: {"success": false, "errors": <detail>} while preserving the
    original HTTP status code determined by DRF.
    """
    response = exception_handler(exc, context)

    if response is not None:
        response.data = {
            "success": False,
            "errors": response.data,
        }

    return response
