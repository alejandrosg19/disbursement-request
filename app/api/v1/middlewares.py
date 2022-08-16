import falcon
import json


class RequireJSON(object):
    def process_request(self, req):
        if not req.client_accepts_json:
            raise falcon.HTTPNotAcceptable(
                'This API only support json encoded responses'
            )

        if req.method in ('POST', 'PUT'):
            if not req.content_type or 'application/json' not in \
                    req.content_type:
                raise falcon.HTTPUnsupportedMediaType(
                    'this API only support json encoded requests'
                )

    def process_response(self, res):
        if 'response' not in res.context:
            return

        res.body = json.dumps(res.context['response'])
