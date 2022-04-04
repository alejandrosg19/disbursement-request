import boto3
from config.settings import AWS


class S3ServiceProvider:
    client = None

    @staticmethod
    def get_s3_client():
        if S3ServiceProvider.client:
            return S3ServiceProvider.client

        S3ServiceProvider.client = boto3.client(
            's3',
            aws_access_key_id=AWS['aws_access_key_id'],
            aws_secret_access_key=AWS['aws_secret_access_key'],
            region_name=AWS['region_name']
        )
        return S3ServiceProvider.client

    @staticmethod
    def put(data, path, bucket):
        S3ServiceProvider.get_s3_client().put_object(
            Body=data,
            Key=path,
            Bucket=bucket
        )

    @staticmethod
    def put_file(file, path, bucket):
        S3ServiceProvider.get_s3_client().upload_file(
            file,
            bucket,
            path
        )

    @staticmethod
    def get(path, bucket):
        data_object = S3ServiceProvider.get_s3_client().get_object(
            Key=path,
            Bucket=bucket
        )
        return data_object['Body'].read()

    @staticmethod
    def get_link(path_in_aws, bucket, exp):
        return S3ServiceProvider.get_s3_client().generate_presigned_url(
            'get_object', ExpiresIn=exp,
            Params={'Bucket': bucket, 'Key': path_in_aws})
