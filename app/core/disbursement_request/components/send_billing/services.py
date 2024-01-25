class Service:
    @staticmethod
    def run(**kwargs):
        print(kwargs)
        return

        source = environ.get("SOURCE_NOTIFICATION_BILLING", None)
        data_to_send = json.dumps(response)
        try:
            EventBridgeServiceProvider.put_events(
                source=source,
                detail_type='Notification',
                detail=data_to_send
            )
            data_to_log = f"send billing Data: {data_to_send}"
            logger.info(data_to_log)
        except Exception as e:
            error = 'Error when notifying billing {} \ndata send: {}'.format(
                e, data_to_send)
            logger.error(error)
