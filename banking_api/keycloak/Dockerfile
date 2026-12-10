FROM quay.io/keycloak/keycloak:26.6.3
USER root
RUN mkdir -p -m 755 /opt/keycloak/data/import
COPY --chmod=644 realm.json /opt/keycloak/data/import/banking-realm.json
USER 1000
