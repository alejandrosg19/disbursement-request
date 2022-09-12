import boto3
from config.settings import AWS


class SQSServiceProvider:
    client = None

    @staticmethod
    def get_sqs_client():
        if SQSServiceProvider.client:
            return SQSServiceProvider.client

        SQSServiceProvider.client = boto3.client(
            'sqs',
            aws_access_key_id=AWS['aws_access_key_id'],
            aws_secret_access_key=AWS['aws_secret_access_key'],
            region_name=AWS['region_name']
        )
        return SQSServiceProvider.client

    @staticmethod
    def send_message(queue_url, message):
        SQSServiceProvider.get_sqs_client().send_message(
            QueueUrl=queue_url,
            MessageBody=message
        )

    @staticmethod
    def receive_message(
        queue_url,
        max_number_of_messages=1,
        wait_time_seconds=20
    ):
        response = SQSServiceProvider.get_sqs_client().receive_message(
            QueueUrl=queue_url,
            MaxNumberOfMessages=max_number_of_messages,
            WaitTimeSeconds=wait_time_seconds
        )
        return response

    @staticmethod
    def delete_message(queue_url, receipt_handle):
        if not queue_url or not receipt_handle:
            return
        SQSServiceProvider.get_sqs_client().delete_message(
            QueueUrl=queue_url,
            ReceiptHandle=receipt_handle
        )
