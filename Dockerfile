FROM prom/prometheus:latest

ADD ./configs/prometheus.yml /etc/prometheus/
ADD ./configs/web.yml /etc/prometheus/

CMD        [ "--config.file=/etc/prometheus/prometheus.yml", \
             "--storage.tsdb.path=/prometheus", \
             "--web.config.file=/etc/prometheus/web.yml" ]
