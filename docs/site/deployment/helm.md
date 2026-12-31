---
sidebar_position: 1
sidebar_label: Helm
---

# Deploy with Helm

First [prepare the database and the Secret](index.md).

## 1. Write the values

Save this as `values.yaml`:

```yaml
existingSecret: pyadcs-connector-credentials
additionalEnv:
  variables:
    - name: GUNICORN_WORKERS    # see "Processes and memory"
      value: "2"
trusted:
  certificates: |
    -----BEGIN CERTIFICATE-----
    <CERTIFICATE_OF_THE_CA>
    -----END CERTIFICATE-----
```

`trusted.certificates` is the certificate of the CA that issued the [HTTPS certificate of the Windows server](../windows-server.md#3-choose-http-or-https). Leave out `trusted` if you use HTTP. [Processes and memory](../operations.md#processes-and-memory) explains `GUNICORN_WORKERS`.

The connector takes the address of the database from the Secret. The chart values `database.host`, `database.port`, `database.name` and `global.database` have no effect with `existingSecret`.

## 2. Restrict network access

The connector does not authenticate its callers. Anyone who reaches it can use it to issue certificates and to read the passwords of the service accounts, so admit only ILM Core. The network plugin of the cluster must enforce NetworkPolicies.

Add this to `values.yaml`. The example fits a platform that its Helm chart installed in the same namespace:

```yaml
networkPolicy:
  enabled: true
  ingress:
    - podSelector:
        matchLabels:
          app.kubernetes.io/name: platform-core
    - podSelector:
        matchLabels:
          app.kubernetes.io/component: test-connection
```

The second entry admits the pod that `helm test` starts. If you leave out `ingress`, the policy admits all pods in the namespace.

If the Kubernetes Operator installed the platform, the label of ILM Core is `app.kubernetes.io/name: core`. Check the labels of your Core pods:

```bash
kubectl -n ilm get pods --show-labels
```

If ILM Core runs in another namespace, name the namespace and the pods in one entry. An entry with only a `namespaceSelector` admits every pod of that namespace:

```yaml
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: <NAMESPACE>
      podSelector:
        matchLabels:
          app.kubernetes.io/name: platform-core
```

### Replace your own NetworkPolicy

If you already created the NetworkPolicy `pyadcs-connector-access`, keep it and leave `networkPolicy` out of `values.yaml`, or replace it:

1. Run the command of step 3 below, with `helm upgrade` instead of `helm install`.
2. Delete your policy. Until then, both policies apply, and the connector admits what either of them admits:

   ```bash
   kubectl -n ilm delete networkpolicy pyadcs-connector-access
   ```

## 3. Install the chart

Replace `<VERSION>` with a [released version](https://github.com/OmniTrustILM/pyadcs-connector/releases) of the connector, 1.3.0 or later:

```bash
helm install pyadcs-connector \
  oci://hub.omnitrustregistry.com/ilm-helm/pyadcs-connector \
  --version <VERSION> --namespace ilm --values values.yaml --wait
```

## 4. Check the deployment

```bash
helm test pyadcs-connector --namespace ilm
```

The phase of the test must be `Succeeded`. The connector also starts without a database, so check its log too:

```bash
kubectl -n ilm logs deployment/pyadcs-connector-deployment
```

The log must not contain `django.db.utils`, which marks database errors. If it does, or if the pod does not start, see [Troubleshooting](../troubleshooting.md).

## 5. Register the connector

Register it by hand or with the chart.

### By hand

1. In the platform, open **Connectors** and create a connector.
2. Enter the URL `http://pyadcs-connector-service.ilm.svc.cluster.local:8080`, keep the authentication type `None`, and click **Connect**.
3. Select the tab **v1**. This connector can only be registered as v1.
4. Enter a name, for example `PyADCS-Connector`, and create the connector.

### With the chart

The chart can send the registration after each installation and upgrade, unless the number of replicas is 0. Add it to `values.yaml`:

```yaml
registration:
  platformUrl: http://core-service.ilm.svc.cluster.local:8080/api
  name: PyADCS-Connector
  versions:
    - version: v1    # the connector has no interfaces of version 2
```

`platformUrl` is the address of ILM Core with `/api` at the end. If the Kubernetes Operator installed the platform, use the service `core` instead of `core-service`.

1. Run the command of step 3 again, with `helm upgrade` instead of `helm install`.
2. Check the result. A failed registration does not make the upgrade fail, but Helm waits up to three minutes while the chart tries again:

   ```bash
   kubectl -n ilm logs job/pyadcs-connector-register
   ```

   The log is available for one hour. It says `Registered` or `Not registered`, with the reason below. `Already registered` means that the platform already has a connector with this name, or with this URL and version.
3. In the platform, open **Connectors** and approve the new connector.

A later change of the name or of the URL does not change a connector that is already registered.

Continue with the [integration guide](../integration-guide.md).

## Change other values

The [configuration reference](configuration.md) lists the settings of the connector. All values of the chart, with their descriptions:

```bash
helm show values oci://hub.omnitrustregistry.com/ilm-helm/pyadcs-connector --version <VERSION>
```

Apply a change with `helm upgrade` and the same options as in step 3. After you change a Secret that you created, restart the pod yourself:

```bash
kubectl -n ilm rollout restart deployment pyadcs-connector-deployment
```

## Remove the connector

```bash
helm uninstall pyadcs-connector --namespace ilm
```

The CAs and their certificates do not change. The database, your Secret and the registration in the platform remain. Remove the registration in the platform by hand.
