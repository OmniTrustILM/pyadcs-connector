---
sidebar_position: 5
---

# Operate the connector

## Monitor the connector

`/v1/health` shows whether the connector answers. It does not check the database or the Windows servers: the platform can show the connector as healthy while both are unreachable. So also watch the results of the operations, and the log.

The connector has no metrics. Its log is the log of the container.

## Processes and memory

The connector runs several worker processes, and each one answers four requests at the same time by default. By default, it starts one worker for each CPU of the Kubernetes node, also when the container has a CPU limit. An idle worker needs about 30 MB of memory, so on a large node the connector uses several hundred megabytes. Set the number yourself, for example to 2:

```yaml
additionalEnv:
  variables:
    - name: GUNICORN_WORKERS
      value: "2"
```

With the Kubernetes Operator, add the variable to `spec.env`.

A discovery keeps all certificates that it found in memory until it is complete. For CAs with very many certificates, plan more memory, or limit the discovery with a template or a date.

## Run more than one replica

You can run several replicas. They share the database, and only one of them at a time cleans it up.

## Restart during a discovery

A discovery runs in the pod that started it, and does not continue after a restart. By default, the platform shows it as **In Progress**, after 6 hours as **Warning**, and after 12 hours as **Failed**. Delete it and start a new one. Before you restart or upgrade the connector, wait until the discoveries are complete.

## Clean-up of the database

When you delete a discovery, its certificates stay in the database of the connector until a clean-up removes those that no other discovery uses. It runs once a day. The [configuration reference](deployment/configuration.md) lists its settings. The inventory of the platform does not change.

## Change the password of the service account

The connector keeps its own copy of the password. After you change it in the domain:

1. Change the credential in the platform.
2. Edit each authority that uses it, select the credential again, and save it. The connector tests the login.

## Back up the database

The database holds the authorities, with the password of the service account in readable form. Back up the schema of the connector, `pyadcs` unless you changed `DATABASE_SCHEMA`, and protect the backup like the password itself. The platform refers to the authorities: without them, it cannot use its RA profiles.

## Upgrade

1. Back up the database, and wait until the discoveries are complete.
2. Install the new version:
   - With the Kubernetes Operator, change `spec.image.tag` and apply the resource.
   - With Helm, use the values of your installation. Remove `image.tag` and `image.digest` from them first if you did not set them on purpose: otherwise the old image stays in use. If your Helm release has another name, use it in the command.

     ```bash
     helm upgrade pyadcs-connector \
       oci://hub.omnitrustregistry.com/ilm-helm/pyadcs-connector \
       --version <VERSION> --namespace ilm --values values.yaml --wait
     ```

   - As part of the platform chart, upgrade the platform.

3. Check that the log does not contain `django.db.utils`, which marks database errors, and open the RA profile of an authority for editing: its lists of CAs and templates come from the Windows server.

The connector updates its tables when it starts. To go back to an older version, stop the connector, restore the backup, and then install the older version.
