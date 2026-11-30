"""A local operation endpoint borrowing an already-owned native campaign.

No provider credential, ledger, campaign lock or budget is created. The owner
must supply an authorized NoRetryGateway. No service starts at module import.
"""
from contextlib import contextmanager
from pathlib import Path
import secrets
import threading

from .auto_ontology_bridge import _save
from .extension_gateway import Denied, validate_operation_id
from .extension_gateway_http import create_server


class _Borrowed:
    def __init__(self, gateway, request_handler=None):
        self.gateway = gateway
        self.config = gateway.config
        self._secret = gateway._secret  # inspected only by dummy-token validation
        self.lock = threading.Lock()
        self.closed = threading.Event()
        self.request_handler = request_handler

    def handle(self, route, payload, *, operation_id):
        with self.lock:
            if self.closed.is_set():
                raise Denied('operation endpoint closed')
            handler = self.request_handler or self.gateway.handle
            return handler(route, payload, operation_id=operation_id)

    def close(self):
        # Signal before waiting: queued handlers cannot become admitted work
        # while the already-admitted request drains under the lock.
        self.closed.set()
        with self.lock:
            pass


class NativeOperationGateway:
    def __init__(self, gateway, output_root, *, request_handler=None):
        from .shared_server import NoRetryGateway
        if not isinstance(gateway, NoRetryGateway):
            raise ValueError('Existing owned no-retry native gateway required')
        self.gateway = gateway
        self.output_root = Path(output_root).resolve()
        # Trusted operator injection only; never selected by HTTP payloads.
        if request_handler is not None and not callable(request_handler):
            raise ValueError('Trusted request handler must be callable')
        self.request_handler = request_handler

    @contextmanager
    def open(self, operation_id):
        validate_operation_id(operation_id)
        if operation_id is None:
            raise ValueError('Durable operation identifier required')
        self.output_root.mkdir(parents=True, exist_ok=True, mode=0o700)
        folder = self.output_root / operation_id
        folder.mkdir(mode=0o700, exist_ok=False)
        path = folder / 'gateway-state.json'
        state = {'format': 'native-operation-gateway-1', 'operation_id': operation_id,
                 'status': 'starting', 'retry': 'none',
                 'scope': 'borrow_existing_campaign_no_new_allowance'}
        _save(path, state)
        borrowed = _Borrowed(self.gateway, self.request_handler)
        server = thread = None
        try:
            chat = [m.alias for m in self.gateway.config.models if m.kind == 'chat']
            embeddings = [m.alias for m in self.gateway.config.models if m.kind == 'embedding']
            if len(chat) != 1 or len(embeddings) != 1:
                raise ValueError('Exactly one configured native chat and embedding alias required')
            token = secrets.token_hex(32)
            server = create_server(borrowed, token, operation_id=operation_id)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            state['status'] = 'running'
            _save(path, state)
            yield {'endpoint': f'http://127.0.0.1:{server.server_port}/v1', 'token': token,
                   'chat_model': chat[0], 'embedding_model': embeddings[0]}
            state['status'] = 'closed'
        except BaseException as exc:
            state.update(status='failed', error_class=type(exc).__name__)
            raise
        finally:
            borrowed.close()
            if server is not None:
                if thread is not None and thread.is_alive():
                    server.shutdown()
                    thread.join(timeout=5)
                server.server_close()
            state['usage'] = self.gateway.operation_usage(operation_id)
            state['usage_snapshot'] = 'after_endpoint_closed_and_inflight_drained'
            _save(path, state)

    def receipt(self, operation_id):
        import json
        validate_operation_id(operation_id)
        if operation_id is None:
            raise ValueError('Durable operation identifier required')
        return json.loads((self.output_root / operation_id / 'gateway-state.json').read_text())
