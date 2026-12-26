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

The connector does not authenticate its callers, and the chart creates no NetworkPolicy. Anyone who reaches the connector can use it to issue certificates and to read the passwords of the service accounts. Admit only ILM Core before you install it. The network plugin of the cluster must enforce NetworkPolicies.

This example fits a platform that its Helm chart installed in the same namespace:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: pyadcs-connector-access
  namespace: ilm
spec:
  podSelector:
    matchLabels:
      app.kubernetes.io/name: pyadcs-connector
  policyTypes: [Ingress]
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app.kubernetes.io/name: platform-core
        - podSelector:
            matchLabels:
              app.kubernetes.io/component: test-connection
      ports:
        - port: 8080
```

The second entry admits the pod that `helm test` starts. If the Kubernetes Operator installed the platform, the label of ILM Core is `app.kubernetes.io/name: core`. Check the labels of your Core pods:

```bash
kubectl -n ilm get pods --show-labels
```

If the platform runs in another namespace, use the `from` entry with the `namespaceSelector` from [Network access](operator.md#network-access).

Then save the policy as `networkpolicy.yaml` and apply it:

```bash
kubectl apply -f networkpolicy.yaml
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

1. In the platform, open **Connectors** and create a connector.
2. Enter the URL `http://pyadcs-connector-service.ilm.svc.cluster.local:8080`, keep the authentication type `None`, and click **Connect**.
3. Select the tab **v1**. This connector can only be registered as v1.
4. Enter a name, for example `PyADCS-Connector`, and create the connector.

Continue with the [integration guide](../integration-guide.md).

## Change other values

The [configuration reference](configuration.md) lists the settings of the connector. All values of the chart, with their descriptions:

```bash
helm show values oci://hub.omnitrustregistry.com/ilm-helm/pyadcs-connector --version <VERSION>
```

Apply a change with `helm upgrade` and the same options as in step 3. After you change the Secret, restart the pod yourself:

```bash
kubectl -n ilm rollout restart deployment pyadcs-connector-deployment
```

## Remove the connector

```bash
helm uninstall pyadcs-connector --namespace ilm
```

The CAs and their certificates do not change. The database, your Secret, the NetworkPolicy and the registration in the platform remain. Remove the registration in the platform by hand.
