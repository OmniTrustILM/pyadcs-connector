---
sidebar_position: 6
---

# Troubleshooting

Start with the log of the connector. With Helm:

```bash
kubectl -n ilm logs deployment/pyadcs-connector-deployment
```

With the Kubernetes Operator:

```bash
kubectl -n ilm logs deployment/pyadcs-connector
```

## The connector does not start

| Symptom | Cause | Solution |
|---|---|---|
| The pod is in `CreateContainerConfigError`. With the Kubernetes Operator, there can also be no pod, and the `Connector` is `Failed` | The Secret or one of its keys is missing | [Create the Secret](deployment/index.md#2-create-the-secret) in the namespace of the connector |
| The log says `Worker failed to boot` and `Unknown level` | `LOG_LEVEL` has a value that the connector does not know | Set `DEBUG`, `INFO`, `WARN` or `ERROR` |
| The pod is restarted with the reason `OOMKilled` | The connector runs more worker processes than the memory limit allows | [Set the number of workers](operations.md#processes-and-memory) |

## The connector starts, but its operations fail

If the log contains `django.db.utils`, the connector cannot use its database. It stays online in the platform, but no operation works.

| Message in the log | Solution |
|---|---|
| `could not translate host name`, `Connection refused`, or a timeout | Correct the host and the port of the database |
| `password authentication failed` | Correct the user and the password |
| `permission denied for database` | Make the user the owner of the database, or grant it `CREATE` on the database |

After you correct the Secret or the database, restart the pod. The connector creates its tables only when it starts.

## The platform does not reach the connector

| Symptom | Cause | Solution |
|---|---|---|
| The connector is offline in the platform | The URL is wrong, or a NetworkPolicy blocks ILM Core | Check the URL, and admit the pods of ILM Core |
| The registration fails | The connector was added as v2 | Add it as v1 |

## An authority cannot be saved

| Message | Cause | Solution |
|---|---|---|
| `Connection aborted` or `Remote end closed connection`, with port 5986 | The connector uses HTTP on the HTTPS port | Switch **Use HTTPS** on, and save. See [Create the authority](integration-guide.md#2-create-the-authority) |
| `CERTIFICATE_VERIFY_FAILED` | The connector does not trust the certificate of the server, or the address is not a name in the certificate | [Add the CA certificate](deployment/configuration.md#trust-the-certificate-of-the-windows-server), or enter the name that is in the certificate |
| `Failed to resolve` | The host name is unknown in the cluster | Check the name, or make it known to the DNS of the cluster |
| `Connection refused`, or a timeout | WinRM does not listen on this port, or a firewall blocks the cluster | [Check the listener and the firewall](windows-server.md#3-choose-http-or-https) |
| `Unable to connect to proxy` | The connector uses a proxy for the Windows server | [Exclude the server from the proxy](deployment/configuration.md#use-a-proxy) |
| `Received error status from the server`, often with `0x8009030c` | The user or the password is wrong, or the account is locked | Correct the credential, select it again in the authority, and save |
| `did not negotiate 128-bit encryption` | The Windows server allows only weak NTLM keys | Allow 128-bit keys on the server, in the policy **Network security: Minimum session security for NTLM SSP based (including secure RPC) servers** |
| `Access is denied` | The account may not open a WinRM command shell | Run `winrm configSDDL default` on the server, add the account, and allow **Read** and **Execute** |
| An error 500 of the server, with HTTPS | WinRM cannot read the private key of its certificate | On the server, give the account `NETWORK SERVICE` read access to the private key |
| `Authority instance with name ... already exists` | Another authority in the connector has this name | Choose another name |

If the login still fails, [test it from Windows](windows-server.md#6-test-the-login). Check that CredSSP is enabled on the server and that the account is a member of `Remote Management Users`.

## The lists of CAs and templates are empty

The connector logged in, but PowerShell on the server found nothing. Usual causes:

- The module PSPKI is not installed for all users.
- The server is not a CA, and the management tools for AD CS are missing.
- The service account may not read the CAs or the templates.

Log in to the server with the service account and repeat the commands in [Install the PSPKI module](windows-server.md#1-install-the-pspki-module).

## A certificate cannot be issued

| Message | Cause | Solution |
|---|---|---|
| `The CA refused the request ...` | The CA denied the request, or could not process it. The message contains the reason of the CA | Correct the cause. The request is under **Failed Requests**, as described below |
| `Timeout waiting for certificate (request ...)` | The CA did not issue the certificate in time, or the request waits for the approval of a CA manager | On the CA, open the console **Certification Authority** and look for the number of the request, as described below |
| Another error of `Submit`, for example `The RPC server is unavailable` | The Windows server could not send the request to the CA, or lost the connection | Check that the CA runs, that the Windows server reaches it over RPC, that the `ConfigString` is correct, and that the account has **Request Certificates** on the CA |
| `list index out of range` | The `ConfigString` has no backslash. It must have the form `server\CA name` | Copy it from the output of `Get-CertificationAuthority` |
| `The command line is too long` | The certificate request is too large for a Windows command, for example with an RSA key of 8192 bits, or with an RSA key of 4096 bits and more than about ten names | Use a smaller key or fewer names |

Where you find the request:

- **Failed Requests**: the CA denied it, and shows the reason. Common reasons are that the CA does not publish the template, that the account may not enroll, or that the key is too small for the template.
- **Pending Requests**: the template needs an approval. [Turn it off](windows-server.md#5-prepare-the-certificate-template) for this template.
- **Issued Certificates**: the CA issued the certificate too late for the connector. Set `ADCS_ISSUE_POLLING_TIMEOUT` to a higher value, for example `10000`. A [discovery](integration-guide.md#5-discover-existing-certificates) adds the certificate to the inventory.

## A certificate cannot be revoked

The message is `The CA did not revoke the certificate ...`. The account may not revoke certificates, or the RA profile names another CA than the one that issued the certificate. Give the account the permission **Issue and Manage Certificates**, or correct the RA profile, and revoke the certificate again.

The connector up to version 1.2.1 did not notice when the CA refused a revocation. The platform can then show a certificate as revoked that is still valid in the CA. Revoke it in the console **Certification Authority**.

## A discovery fails or stays in progress

| Symptom | Cause | Solution |
|---|---|---|
| The reason is `list index out of range` | The `ConfigString` has no backslash. It must have the form `server\CA name` | Copy it from the output of `Get-CertificationAuthority` |
| It stays in progress, and becomes a warning or fails after hours | The connector was restarted during the discovery | Delete the discovery and start a new one |
| It finds nothing | The account may not read the database of the CA, the `ConfigString` names an unknown CA, or the filters match no certificate | Give the account the permission **Read** on the CA, and check the `ConfigString` and the filters |
