---
sidebar_position: 1
---

# PyADCS Connector

The PyADCS Connector connects the ILM platform to Microsoft Active Directory Certificate Services (AD CS). In these pages, "the platform" is the ILM platform. It opens a Windows Remote Management (WinRM) session to a Windows server and runs PowerShell commands there, so you install nothing of the platform on Windows.

## How it works

1. You prepare a Windows server of the domain: it accepts WinRM connections and has the PowerShell module PSPKI.
2. You register this server as an [authority](https://docs.otilm.com/docs/certificate-key/concept-design/core-components/authority), with an account of the domain.
3. You create an [RA profile](https://docs.otilm.com/docs/certificate-key/concept-design/core-components/ra-profile) that names a certification authority (CA) and a certificate template. The platform then issues certificates with it.

| Term | Meaning |
|---|---|
| ILM Core | The central service of the platform. It calls the connector |
| Authority | One Windows server that the connector logs in to. All enterprise CAs of its Active Directory forest are available through it |
| RA profile | One CA and one certificate template of this authority |
| Service account | The account of the domain that the connector uses |

## What you can do

- Issue, renew and revoke certificates of enterprise CAs.
- Discover the certificates that the CAs issued, also those that were not requested through the platform.
- Take a certificate from the inventory into an RA profile. The connector looks up its serial number in the CA of the profile, and compares the template.

## What it does not do

- It logs in over WinRM with CredSSP only. You cannot choose Kerberos, NTLM, a client certificate or SSH instead.
- It does not wait for a CA manager. Use templates that issue certificates without approval.
- It does not create or change CAs and certificate templates.

The connector implements version 2 of the [Authority Provider](https://docs.otilm.com/docs/certificate-key/connectors/provider-interfaces/authority-provider-v2) interface and version 1 of the [Discovery Provider](https://docs.otilm.com/docs/certificate-key/connectors/provider-interfaces/discovery-provider) interface, both with the kind `PyADCS-WinRM`. These versions do not decide the registration: you always register this connector as **v1**.

## Where to start

1. [Prepare the Windows server](windows-server.md) and the service account.
2. [Prepare the database and the Secret](deployment/index.md), and deploy the connector.
3. [Create the first authority and issue a certificate](integration-guide.md).
