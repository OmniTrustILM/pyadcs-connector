---
sidebar_position: 4
---

# Integration guide

Create the first authority, issue a certificate with it, and discover the certificates that already exist.

## Before you begin

You need:

- a [prepared Windows server](windows-server.md) and the password of the service account
- the connector, [deployed](deployment/index.md) and registered as a v1 connector
- the [Common Credential Provider](https://docs.otilm.com/docs/certificate-key/connectors/available-connectors/common-credential-provider/overview), which stores the account in the platform

## 1. Create the credential

In the platform, open **Inventory > Credentials** and create a credential with the kind `Basic`. Enter the service account as `EXAMPLE\svc-ilm` or `svc-ilm@example.com`, and its password.

## 2. Create the authority

Open **Inventory > Authorities** and create an authority. Select the connector as **Authority Provider** and `PyADCS-WinRM` as **Kind**. The name must be unique in the connector.

| Attribute | Description |
|---|---|
| Credential Type | `Basic` |
| Credential | The credential from step 1 |
| ADCS server address | DNS name or IP address of the Windows server. With HTTPS, a name that is in its certificate |
| Use HTTPS | On for HTTPS, off for HTTP. **To use HTTPS, switch it off and on again**, even if it is already on: version 1.3.0 does not accept the preselected value ([issue 151](https://github.com/OmniTrustILM/pyadcs-connector/issues/151)) |
| WinRM Port | `5986` for HTTPS, `5985` for HTTP. The suggested value is `5985` |
| WinRM Transport | `CredSSP` |

The connector logs in to the server before it saves the authority. If this fails, see [Troubleshooting](troubleshooting.md#an-authority-cannot-be-saved).

## 3. Create the RA profile

Open **Profiles > RA Profiles** and create an RA profile. Select the authority from step 2:

| Attribute | Description |
|---|---|
| Select CA Method | `Search for all available CAs` shows a list of the enterprise CAs in the forest. `Use the ConfigString to select existing CA` lets you enter one |
| CA Name | With the search: the CA |
| CA ConfigString | Without the search: the `ConfigString` of the CA, for example `ca.example.com\Example Issuing CA` |
| Certificate Template Name | The template. The list shows all templates of the forest. Select one that [the CA publishes](windows-server.md#5-prepare-the-certificate-template) |

Enable the RA profile. If the lists are empty, see [Troubleshooting](troubleshooting.md#the-lists-of-cas-and-templates-are-empty).

## 4. Issue a certificate

Open **Certificates**, create a certificate, and select the RA profile. The connector sends the request to the CA and returns the certificate. You enter no settings of AD CS here: the CA and the template come from the RA profile.

- **Renew** requests a new certificate from the same CA with the same template.
- **Revoke** revokes the certificate in the CA. The connector may not notice when the CA refuses this, for example because the service account may not manage certificates. The platform then shows the certificate as revoked, but it is still valid in the CA. After the first revocation, check that the CA lists the certificate under **Revoked Certificates**. For the reasons `privilegeWithdrawn` and `aACompromise`, the connector revokes the certificate as `Unspecified`. The certificate appears in the next CRL of the CA.

The console **Certification Authority** on the CA shows the certificate under **Issued Certificates** or **Revoked Certificates**.

## 5. Discover existing certificates

[Create a discovery](https://docs.otilm.com/docs/certificate-key/quick-start/certificate-discovery/create-discovery) with the connector as **Discovery Provider** and the kind `PyADCS-WinRM`:

| Attribute | Description |
|---|---|
| Authority Instance | The authority from step 2 |
| Select CA Method | As for the RA profile |
| CA Name | One or more CAs. Empty means all enterprise CAs of the forest |
| CA ConfigString | The `ConfigString` of one CA |
| Certificate Template Name | One or more templates. Empty means all templates |
| Issued After | Only certificates that are valid from this date or later |

The discovery finds issued and revoked certificates, also expired ones. The first run over a large CA can take long. By default, the platform stops waiting after 12 hours. For a very large CA, run several discoveries with different templates. For regular runs, set **Issued After**.

Run one discovery for each CA. If one discovery covers several CAs, the platform shows the name of the first CA for all certificates ([issue 167](https://github.com/OmniTrustILM/pyadcs-connector/issues/167)).
