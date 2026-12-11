.PHONY: test demo doctor

test:
	python3 -m unittest discover -s tests -v

demo:
	python3 -m qnx_contract_gate demo --out artifacts/demo

doctor:
	python3 -m qnx_contract_gate doctor
