"""Observe the original response codec of the sequential, same-host practice gateway."""
from functools import wraps
import mmap
import os
from pathlib import Path
import struct
from threading import local
from time import perf_counter_ns

# One fixed slot per possible game frame in a 30-second maze.
FRAMES = range(4, 600, 4)
HEADER = struct.Struct("<6Q")
TRAILER = struct.Struct("<Q")
CAPACITY = 2048
STRIDE = HEADER.size + CAPACITY + TRAILER.size


class Journal:
    def __init__(self, role):
        path = Path(os.environ["SDCP_PRACTICE_RPC_TRACE"]) / (role + ".bin")
        with path.open("xb+") as output:
            output.truncate(STRIDE * len(FRAMES))
            self.buffer = mmap.mmap(output.fileno(), 0)

    def store(self, frame, boundary, start, end, data):
        if frame not in FRAMES or len(data) > CAPACITY:
            return
        offset = FRAMES.index(frame) * STRIDE
        calls = struct.unpack_from("<Q", self.buffer, offset)[0]
        HEADER.pack_into(self.buffer, offset, calls + 1, frame, boundary, start, end, len(data))
        data_start = offset + HEADER.size
        self.buffer[data_start:data_start + len(data)] = data
        TRAILER.pack_into(self.buffer, offset + STRIDE - TRAILER.size, perf_counter_ns())


def track_frames(mark):
    import rpc_probe
    state = local()
    stamp = rpc_probe.stamp

    @wraps(stamp)
    def measured(row, name):
        stamp(row, name)
        if name == mark:
            state.frame = row.get("frame")

    rpc_probe.stamp = measured
    return state


def install_server():
    from kaggle_evaluation.core import relay
    state = track_frames("server_return")
    journal = Journal("encoder")
    pending = {}
    service = relay.KaggleEvaluationServiceServicer
    response_type = relay.kaggle_evaluation_proto.KaggleEvaluationResponse
    send, serialize = service.Send, response_type.SerializeToString

    @wraps(send)
    def measured_send(self, request, context):
        if request.name != "predict":
            return send(self, request, context)
        state.frame = None
        response = send(self, request, context)
        boundary = perf_counter_ns()
        if state.frame is not None:
            pending[id(response)] = (response, state.frame, boundary)
        return response

    @wraps(serialize)
    def measured_serialize(response, *args, **kwargs):
        entry = pending.pop(id(response), None)
        if entry is None:
            return serialize(response, *args, **kwargs)
        start = perf_counter_ns()
        data = serialize(response, *args, **kwargs)
        end = perf_counter_ns()
        original, frame, boundary = entry
        if response is original:
            journal.store(frame, boundary, start, end, data)
        return data

    service.Send = measured_send
    response_type.SerializeToString = measured_serialize


def install_client():
    from kaggle_evaluation.core import relay
    state = track_frames("client_send")
    journal = Journal("decoder")
    response_type = relay.kaggle_evaluation_proto.KaggleEvaluationResponse
    send, deserialize = relay.Client._send_to_stub, response_type.FromString
    # gRPC may run its decoder on a different thread. Match the returned object
    # by identity; simultaneous non-predict responses cannot supply the row.
    active = None

    @wraps(deserialize)
    def measured_deserialize(data, *args, **kwargs):
        start = perf_counter_ns()
        response = deserialize(data, *args, **kwargs)
        end = perf_counter_ns()
        records = active
        if records is not None:
            records[id(response)] = (response, start, end, data)
        return response

    @wraps(send)
    def measured_send(self, request, timeout):
        nonlocal active
        if request.name != "predict":
            return send(self, request, timeout)
        if active is not None:
            raise ValueError("Overlapping predict requests in the sequential diagnostic")
        frame = getattr(state, "frame", None)
        active = {}
        try:
            response = send(self, request, timeout)
            boundary = perf_counter_ns()
            entry = active.get(id(response))
            if entry is not None and entry[0] is response and frame is not None:
                journal.store(frame, boundary, *entry[1:])
            return response
        finally:
            active = None

    relay.Client._send_to_stub = measured_send
    response_type.FromString = staticmethod(measured_deserialize)
