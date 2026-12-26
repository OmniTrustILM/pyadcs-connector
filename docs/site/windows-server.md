---
sidebar_position: 2
---

# Prepare the Windows server

The connector logs in to one Windows server and manages the enterprise CAs of the Active Directory forest from there. This can be the server of the CA or another member of the domain. Run all commands on this server as an administrator, in the 64-bit Windows PowerShell 5.1 that is part of Windows. Do not use PowerShell 7: it keeps its modules in another folder, where the connector does not find them.

You need:

- a domain with an enterprise CA
- a certificate template that the connector may use, see [step 5](#5-prepare-the-certificate-template)
- if this server is not the CA: access from it to the CA over RPC, which is port 135 and the dynamic RPC ports
- NTLM allowed for the login to this server. The connector has no Kerberos configuration, so CredSSP normally uses NTLM

## 1. Install the PSPKI module

The connector uses the module [PSPKI](https://github.com/PKISolutions/PSPKI). Install it for all users:

```powershell
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Install-Module -Name PSPKI -Scope AllUsers
```

If the server is not the CA itself, also install the management tools for AD CS:

```powershell
Install-WindowsFeature RSAT-ADCS-Mgmt
```

Check that the module finds your CAs and templates:

```powershell
Import-Module PSPKI
Get-CertificationAuthority | Format-Table Name, ConfigString, IsAccessible
Get-CertificateTemplate | Format-Table Name, DisplayName
```

`IsAccessible` must be `True` for the CA that you want to use. Note its `ConfigString`. It has the form `server\CA name` and identifies the CA.

## 2. Enable WinRM with CredSSP

```powershell
winrm quickconfig
Enable-WSManCredSSP -Role Server
```

CredSSP passes the password of the service account to the server. The server needs it to log in to the CA and to Active Directory. Only use a server that you trust with this account.

Check that `CredSSP = true` is in the output:

```powershell
winrm get winrm/config/service/auth
```

## 3. Choose HTTP or HTTPS

| | HTTP, port 5985 | HTTPS, port 5986 |
|---|---|---|
| Encryption | CredSSP encrypts the messages | TLS |
| Identity of the server | Not checked by a certificate | The connector checks the certificate |
| Effort | None, `winrm quickconfig` creates the listener | A certificate for the server, and its CA in the configuration of the connector |

Use HTTPS in production. The server needs a certificate for server authentication, with its DNS name as a subject alternative name. Install it with its private key in the store **Personal** of the computer, and find its thumbprint:

```powershell
Get-ChildItem Cert:\LocalMachine\My | Format-Table Subject, Thumbprint, NotAfter
```

Create the listener with this thumbprint:

```powershell
New-Item -Path WSMan:\localhost\Listener -Transport HTTPS -Address * `
  -CertificateThumbPrint '<THUMBPRINT>' -Force
```

The connector must [trust the CA of this certificate](deployment/configuration.md#trust-the-certificate-of-the-windows-server).

Then open the port for the nodes of your Kubernetes cluster. For HTTPS:

```powershell
New-NetFirewallRule -Name 'WinRM-HTTPS-In' -DisplayName 'WinRM (HTTPS-In)' `
  -Direction Inbound -Protocol TCP -LocalPort 5986 -Action Allow `
  -RemoteAddress '<CLUSTER_NETWORK>'
```

`<CLUSTER_NETWORK>` is the address range from which the connections of the cluster arrive, for example `10.20.0.0/16`. This is usually the network of the nodes.

`winrm quickconfig` opens port 5985 by itself. If you chose HTTPS and nothing else uses WinRM over HTTP, close that port again:

```powershell
Disable-NetFirewallRule -Name 'WINRM-HTTP-In-TCP*'
```

## 4. Create the service account

Create a user in the domain, for example `EXAMPLE\svc-ilm`. It must not be a member of the group **Protected Users**: the domain refuses the NTLM login of its members.

Give it these permissions:

| Where | Permission | Used for |
|---|---|---|
| The Windows server | Member of the local group `Remote Management Users` | Login over WinRM |
| Each CA, tab **Security** of its properties | **Read** and **Request Certificates** | Issue, renew, discover, and check existing certificates |
| Each CA, the same tab | **Issue and Manage Certificates** | Revoke |
| Each certificate template, tab **Security** | **Read** and **Enroll** | Issue and renew |

To add the account to the local group:

```powershell
Add-LocalGroupMember -Group 'Remote Management Users' -Member 'EXAMPLE\svc-ilm'
```

The connector opens a WinRM command shell. If the platform later reports `Access is denied`, run `winrm configSDDL default` on the server, add the account, and allow **Read** and **Execute**.

You set the permissions of a CA in the console **Certification Authority** (`certsrv.msc`), and those of a template in the console **Certificate Templates** (`certtmpl.msc`).

## 5. Prepare the certificate template

You cannot change the settings of the templates that Windows brings in schema version 1, such as **Web Server**. Right-click such a template in the console **Certificate Templates**, select **Duplicate Template**, and use the copy.

Check these settings of the template:

| Tab | Setting | Reason |
|---|---|---|
| **Subject Name** | **Supply in the request** | Otherwise the certificate gets the name of the service account |
| **Issuance Requirements** | **CA certificate manager approval** is off | The connector does not wait for an approval |

Anyone who can request a certificate with such a template chooses its subject. Give **Enroll** to the service account only.

Then publish the template: in the console **Certification Authority**, open the CA, right-click **Certificate Templates**, and select **New > Certificate Template to Issue**.

## 6. Test the login

From another Windows computer, log in with the service account:

```powershell
Enter-PSSession -ComputerName adcs.example.com -Credential EXAMPLE\svc-ilm -Authentication Credssp -UseSSL
```

Leave out `-UseSSL` for HTTP. With it, the Windows computer must trust the CA of the server certificate. The Windows computer must allow CredSSP for this server: `Enable-WSManCredSSP -Role Client -DelegateComputer adcs.example.com`. The connector itself does not need this setting.

In the session, repeat the commands with `Get-CertificationAuthority` and `Get-CertificateTemplate` from step 1. They must show the same CAs and templates. This test uses a PowerShell session and the connector a command shell, so the connector can still be refused with `Access is denied`. See [step 4](#4-create-the-service-account).

Continue with the [deployment](deployment/index.md).
