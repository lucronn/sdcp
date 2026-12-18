"""Reuse the serialized tool catalog for the standard public practice request."""
from struct import pack

from kaggle_evaluation.core import serialization
from kaggle_evaluation.core.relay import Client

proto = serialization.kaggle_evaluation_proto


def stock(observation, tools):
    return Client.serialize_request(None, 'predict', {'observation': observation, 'tools': tools})


class UncacheableCatalog(Exception):
    pass


def catalog_key(value):
    """Retain exact scalar types and a separate immutable copy of the catalog."""
    kind = type(value)
    if kind is str or value is None:
        return value
    if kind is bool or kind is int:
        return kind, value
    if kind is float:
        return float, pack('>d', value)
    if kind is list:
        return list, tuple(catalog_key(item) for item in value)
    if kind is dict and all(type(key) is str for key in value):
        return dict, tuple((key, catalog_key(item)) for key, item in value.items())
    raise UncacheableCatalog


class RequestBuilder:
    def __init__(self, fallback=stock):
        self.cached = (object(), None)
        self.fallback = fallback

    def build(self, observation, tools):
        if type(tools) is not list:
            return self.fallback(observation, tools)
        try:
            key = catalog_key(tools)
        except UncacheableCatalog:
            return self.fallback(observation, tools)
        old_key, payload = self.cached
        if old_key != key:
            payload = serialization.serialize(tools)
            self.cached = (key, payload)
        fields = {'observation': serialization.serialize(observation), 'tools': payload}
        argument = proto.Payload(dict_value=proto.PayloadMap(payload_map=fields))
        return proto.KaggleEvaluationRequest(name='predict', args=[argument])


def attach_catalog(client):
    original = client.serialize_request
    cache = RequestBuilder(lambda obs, tools: original('predict', {'observation': obs, 'tools': tools}))

    def prepare(name, /, *args, **kwargs):
        if name == 'predict' and len(args) == 1 and not kwargs:
            arg = args[0]
            if type(arg) is dict and arg.keys() == {'observation', 'tools'} and type(arg['observation']) is dict:
                return cache.build(arg['observation'], arg['tools'])
        return original(name, *args, **kwargs)

    prepare.reuses_tool_catalog = True
    client.serialize_request = prepare
