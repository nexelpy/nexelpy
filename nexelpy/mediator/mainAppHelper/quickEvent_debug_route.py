from ...view.restApi import RestApi

async def quickEventDebugRoute(flag=True,log_level="debug"):
    x= RestApi('/home/mahziar/Desktop/quickevent/dev/nexelpy-test')
    return x.RESPONSE_json(dev_mode=flag,log_level=log_level,qe_debug=flag)