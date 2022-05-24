import boto3
from config.settings import AWS
from sentry_sdk import capture_message


class EventBridgeServiceProvider:
    client = None

    @staticmethod
    def get_sqs_client():
        if EventBridgeServiceProvider.client:
            return EventBridgeServiceProvider.client

        EventBridgeServiceProvider.client = boto3.client(
            'events',
            aws_access_key_id=AWS['aws_access_key_id'],
            aws_secret_access_key=AWS['aws_secret_access_key'],
            region_name=AWS['region_name']
        )
        return EventBridgeServiceProvider.client

    @staticmethod
    def put_events(source, detail_type, detail):
        capture_message({
            'Source': source,
            'DetailType': detail_type,
            'Detail': detail,
            'EventBusName': AWS['event_bus_name']
        })
        EventBridgeServiceProvider.get_sqs_client().put_events(
            Entries=[
                {
                    'Source': source,
                    'DetailType': detail_type,
                    'Detail': detail,
                    'EventBusName': AWS['event_bus_name']
                }
            ]
        )
