import logging

import json
import requests

import zope.interface

from certbot import errors
from certbot import interfaces
from certbot.plugins import dns_common

logger = logging.getLogger(__name__)

BASE_URL = "https://api.reg.ru/api/regru2/"


@zope.interface.implementer(interfaces.IAuthenticator)
@zope.interface.provider(interfaces.IPluginFactory)
class Authenticator(dns_common.DNSAuthenticator):
    description = "Obtain certificates using a DNS TXT record by Reg.ru API."

    def __init__(self, *args, **kwargs):
        super(Authenticator, self).__init__(*args, **kwargs)
        self.credentials = None

    @classmethod
    def add_parser_arguments(cls, add):
        super(Authenticator, cls).add_parser_arguments(
            add, default_propagation_seconds=120
        )
        add(
            "credentials",
            help="Path to Reg.ru credentials",
            default="/etc/letsencrypt/regru.ini",
        )

    def more_info(self):
        return "Deploy TXT dns record by REG RU API"

    def _setup_credentials(self):
        self.credentials = self._configure_credentials(
            "credentials",
            "Path to Reg.ru credentials",
            {
                "username": "Email",
                "password": "Second password for API",
            },
        )

    def _perform(self, domain, validation_name, validation):
        self._get_regru_client().add_txt_record(validation_name, validation)

    def _cleanup(self, domain, validation_name, validation):
        self._get_regru_client().del_txt_record(validation_name, validation)

    def _get_regru_client(self):
        return _RegRuClient(
            self.credentials.conf("username"), self.credentials.conf("password")
        )


class _RegRuClient(object):
    def __init__(self, username, password):
        self.http = _HttpClient()
        self.options = {
            "username": username,
            "password": password,
            "io_encoding": "utf8",
            "show_input_params": 1,
            "output_format": "json",
            "input_format": "json",
        }

    def add_txt_record(self, record_name, record_content):
        data = self._create_params(record_name, {"text": record_content})

        try:
            logger.debug("Attempting to add record: %s", data)
            response = self.http.send(f"{BASE_URL}zone/add_txt", data)
        except requests.exceptions.RequestException as e:
            logger.error("Encountered error adding TXT record: %d %s", e, e)
            raise errors.PluginError(f"Error communicating with the Reg.ru API: {e}")

        if "result" not in response or response["result"] != "success":
            logger.error("Encountered error adding TXT record: %s", response)
            raise errors.PluginError(
                "Error communicating with the Reg.ru API: {0}".format(response)
            )
        logger.debug("Successfully added TXT record")

    def del_txt_record(self, record_name, record_content):
        data = self._create_params(
            record_name, {"record_type": "TXT", "content": record_content}
        )

        try:
            logger.debug("Attempting to delete record: %s", data)
            response = self.http.send(f"{BASE_URL}zone/remove_record", data)
        except requests.exceptions.RequestException as e:
            logger.warning(f"Encountered error deleting TXT record: {e}")
            return

        if "result" not in response or response["result"] != "success":
            logger.warning(f"Encountered error deleting TXT record: {response}")
            return

        logger.debug("Successfully deleted TXT record.")

    def _create_params(self, domain, input_data):
        pieces = domain.split(".")

        input_data["subdomain"] = ".".join(pieces[:-2])
        input_data["domains"] = [{"dname": ".".join(pieces[-2:])}]

        data = self.options.copy()
        data.update({"input_data": json.dumps(input_data)})

        return data


class _HttpClient(object):
    def send(self, url, data):
        response = requests.post(url, data=data)
        response.raise_for_status()
        return response.json()
