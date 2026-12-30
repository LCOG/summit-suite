from azure.core.credentials import AccessToken
from msgraph import GraphServiceClient


class StaticAccessTokenCredential:
    def __init__(self, access_token: str, expires_on: int):
        self.access_token = access_token
        self.expires_on = expires_on

    def get_token(self, *scopes, **kwargs):
        return AccessToken(self.access_token, self.expires_on)

    async def get_token_async(self, *scopes, **kwargs):
        return AccessToken(self.access_token, self.expires_on)


def get_graph_client(access_token: str, expires_on: int):
    credential = StaticAccessTokenCredential(access_token, expires_on)
    scopes = ["https://graph.microsoft.com/.default"]
    return GraphServiceClient(credential, scopes)