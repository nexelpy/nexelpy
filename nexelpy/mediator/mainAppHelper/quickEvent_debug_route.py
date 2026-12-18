from ...view.restApi import RestApi
from ..wraper_handler import wraper_handler


def quickEventDebugRoute(app, log_level="debug"):
    async def handler():
        x = RestApi(app.file)
        return x.RESPONSE_json(
            dev_mode=app.quickEvent_debug_flag,
            log_level=log_level,
            qe_debug=app.quickEvent_debug_flag,
        )

    app.add_route(
        "/nexelpy/quickevent/debug-mode",
        wraper_handler(handler),
        methods=["GET"],
    )
