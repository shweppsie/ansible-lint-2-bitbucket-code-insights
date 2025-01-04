FROM pipelinecomponents/ansible-lint:0.75.0

COPY scripts/*.sh /usr/local/bin/

CMD [ "/usr/local/bin/run-lint.sh" ]
