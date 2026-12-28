def applied(receipt, tool, start, frame):
    ran, received = receipt.get('run_frame'), receipt.get('received_frame')
    return (receipt.get('tool') == tool and receipt.get('ok') is True and receipt.get('frame') == frame
            and receipt.get('error') is None and not any(receipt.get(k) for k in ('dropped', 'replaced', 'notice'))
            and type(ran) is int and type(received) is int and start < ran <= received <= frame)
