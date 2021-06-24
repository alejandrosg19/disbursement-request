import boto3
from config.settings import AWS


class SNSServiceProvider:
    client = None

    @staticmethod
    def get_sns_client():
        if SNSServiceProvider.client:
            return SNSServiceProvider.client

        SNSServiceProvider.client = boto3.client(
            'sns',
            aws_access_key_id=AWS['aws_access_key_id'],
            aws_secret_access_key=AWS['aws_secret_access_key'],
            region_name=AWS['region_name']
        )
        return SNSServiceProvider.client

    @staticmethod
    def publish(topic, message, subject):
        SNSServiceProvider.get_sns_client().publish(
            TopicArn=topic,
            Message=message,
            Subject=subject
        )
