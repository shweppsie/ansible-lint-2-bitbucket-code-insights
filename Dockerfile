FROM pipelinecomponents/ansible-lint:0.75.0

COPY scripts/ /usr/local/bin/

RUN [ "/usr/local/bin/run-lint.sh" ]
