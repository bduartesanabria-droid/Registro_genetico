"""Small Web3 adapter for the GeneticRegistry Solidity contract."""

import os

from web3 import Web3
from web3.exceptions import TimeExhausted


CONTRACT_ABI = [
    {
        "inputs": [{"internalType": "bytes32", "name": "animalKey", "type": "bytes32"},
                   {"internalType": "bytes32", "name": "recordHash", "type": "bytes32"}],
        "name": "registerRecord",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "inputs": [{"internalType": "bytes32", "name": "animalKey", "type": "bytes32"}],
        "name": "verifyRecord",
        "outputs": [
            {"internalType": "bool", "name": "exists", "type": "bool"},
            {"internalType": "bytes32", "name": "recordHash", "type": "bytes32"},
            {"internalType": "uint64", "name": "registeredAt", "type": "uint64"},
            {"internalType": "address", "name": "registrar", "type": "address"},
        ],
        "stateMutability": "view",
        "type": "function",
    },
]


class BlockchainError(RuntimeError):
    """A connection, signing, confirmation, or verification failure."""


class GeneticRegistryClient:
    def __init__(self, rpc_url, private_key, contract_address, timeout=20):
        if not rpc_url or not private_key or not contract_address:
            raise BlockchainError(
                "Falta BLOCKCHAIN_RPC_URL, BLOCKCHAIN_PRIVATE_KEY o BLOCKCHAIN_CONTRACT_ADDRESS."
            )
        self.web3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": timeout}))
        try:
            if not self.web3.is_connected():
                raise BlockchainError("No se pudo conectar al RPC configurado.")
        except BlockchainError:
            raise
        except Exception as error:
            raise BlockchainError("No se pudo conectar al RPC configurado.") from error
        try:
            self.account = self.web3.eth.account.from_key(private_key)
            self.contract_address = Web3.to_checksum_address(contract_address)
        except Exception as error:
            raise BlockchainError("La clave o dirección del contrato no es válida.") from error
        try:
            self.chain_id = self.web3.eth.chain_id
        except Exception as error:
            raise BlockchainError("No se pudo consultar la red del RPC configurado.") from error
        self.contract = self.web3.eth.contract(
            address=self.contract_address,
            abi=CONTRACT_ABI,
        )

    @classmethod
    def from_env(cls):
        return cls(
            rpc_url=os.environ.get("BLOCKCHAIN_RPC_URL", ""),
            private_key=os.environ.get("BLOCKCHAIN_PRIVATE_KEY", ""),
            contract_address=os.environ.get("BLOCKCHAIN_CONTRACT_ADDRESS", ""),
            timeout=int(os.environ.get("BLOCKCHAIN_RPC_TIMEOUT", "20")),
        )

    @staticmethod
    def animal_key(animal_id):
        return Web3.keccak(text=animal_id)

    @staticmethod
    def hash_bytes(record_hash):
        try:
            raw_hash = bytes.fromhex(record_hash)
        except ValueError as error:
            raise BlockchainError("El hash del registro no es hexadecimal válido.") from error
        if len(raw_hash) != 32:
            raise BlockchainError("El hash del registro debe tener 32 bytes (SHA-256).")
        return raw_hash

    def register_record(self, animal_id, record_hash):
        animal_key = self.animal_key(animal_id)
        expected_hash = self.hash_bytes(record_hash)
        try:
            exists, existing_hash, _, _ = self.contract.functions.verifyRecord(animal_key).call()
        except Exception as error:
            raise BlockchainError("No se pudo consultar el contrato antes de registrar.") from error
        if exists:
            if bytes(existing_hash) != expected_hash:
                raise BlockchainError("El ejemplar ya tiene otro hash inmutable registrado en la blockchain.")
            return {
                "tx_hash": None,
                "block_number": None,
                "chain_id": int(self.chain_id),
                "contract_address": self.contract_address,
            }
        function = self.contract.functions.registerRecord(
            animal_key,
            expected_hash,
        )
        try:
            transaction = function.build_transaction({
                "from": self.account.address,
                "nonce": self.web3.eth.get_transaction_count(self.account.address, "pending"),
                "chainId": self.chain_id,
                "gas": function.estimate_gas({"from": self.account.address}),
                "gasPrice": self.web3.eth.gas_price,
            })
            signed = self.account.sign_transaction(transaction)
            transaction_hash = self.web3.eth.send_raw_transaction(signed.raw_transaction)
            receipt = self.web3.eth.wait_for_transaction_receipt(transaction_hash, timeout=120)
        except TimeExhausted as error:
            raise BlockchainError("La transacción no se confirmó dentro del tiempo límite.") from error
        except Exception as error:
            raise BlockchainError(
                "No se pudo registrar el hash en la blockchain. Revisa RPC, autorización y fondos de gas."
            ) from error
        if receipt["status"] != 1:
            raise BlockchainError("La transacción fue minada pero falló en el contrato.")
        return {
            "tx_hash": self.web3.to_hex(receipt["transactionHash"]),
            "block_number": int(receipt["blockNumber"]),
            "chain_id": int(self.chain_id),
            "contract_address": self.contract_address,
        }

    def verify_record(self, animal_id, record_hash):
        try:
            exists, on_chain_hash, registered_at, registrar = (
                self.contract.functions.verifyRecord(self.animal_key(animal_id)).call()
            )
        except Exception as error:
            raise BlockchainError("No se pudo consultar el contrato a través del RPC configurado.") from error
        expected_hash = self.hash_bytes(record_hash)
        if not exists or bytes(on_chain_hash) != expected_hash:
            return {
                "valid": False,
                "registered_at": int(registered_at),
                "registrar": registrar,
            }
        return {
            "valid": True,
            "registered_at": int(registered_at),
            "registrar": registrar,
        }
