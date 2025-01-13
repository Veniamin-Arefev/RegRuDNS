import requests

username = "123"
password = "123"
domain_name = "123"

a = requests.post(
    "https://api.reg.ru/api/regru2/zone/get_resource_records",
    data={
        "output_content_type": "json",
        "username": username,
        "password": password,
        "domain_name": domain_name,
    },
)

a = requests.post(
    "https://api.reg.ru/api/regru2/zone/add_txt",
    data={
        "output_content_type": "json",
        "username": username,
        "password": password,
        "domain_name": domain_name,
        "subdomain": "hehe",
        "text": "hoho",
    },
)

a = requests.post(
    "https://api.reg.ru/api/regru2/zone/remove_record",
    data={
        "output_content_type": "json",
        "username": username,
        "password": password,
        "domain_name": domain_name,
        "subdomain": "_acme-challenge",
        "record_type": "TXT",
    },
)

print(a.status_code)
print(a.text)
