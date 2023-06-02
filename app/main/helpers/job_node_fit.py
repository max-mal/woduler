from main.dto import JobSpecDto, NodeMetadataDto
import jsonpath_ng


class JobSpecInvalidReqName(Exception):
    pass


class JobSpecInvalidReqOperator(Exception):
    pass


class JobNodeFitChecker:
    OP_EQ = 'eq'
    OP_GT = 'gt'
    OP_GTE = 'gte'
    OP_LT = 'lt'
    OP_LTE = 'lte'
    OP_CONTAINS = 'contains'
    OP_NCONTAINS = 'ncontains'

    GRP_AND = 'and'
    GRP_OR = 'or'

    def __init__(self, spec: JobSpecDto, metadata: NodeMetadataDto) -> None:
        self.spec = spec
        self.metadata = metadata
        self.metadata_dict = self.metadata.dict()

    def check(self) -> bool:
        for req in self.spec.requirements.keys():
            if not self.check_requirement(
                req,
                self.spec.requirements[req]
            ):
                return False

        return True

    def check_requirement(self, req: str, value):
        if req == self.GRP_OR:
            for inner_req in value.keys():
                inner_value = value[inner_req]
                if self.check_requirement(inner_req, inner_value):
                    return True

            return False

        if req == self.GRP_AND:
            for inner_req in value.keys():
                inner_value = value[inner_req]
                if not self.check_requirement(inner_req, inner_value):
                    return False

            return True

        name, operator = self.parse_req(req)
        return self.check_req(name, operator, value)

    def parse_req(self, req: str):
        parts = req.split('__')
        name = parts[0]
        operator = self.OP_EQ

        if len(parts) == 2:
            operator = parts[1]
        elif len(parts) > 2:
            raise JobSpecInvalidReqName(req)

        return name, operator

    def check_req(self, name: str, operator: str, value):
        node_value = self.get_node_value(name)

        if operator == self.OP_EQ:
            return node_value == value
        elif operator == self.OP_GT:
            return node_value > value
        elif operator == self.OP_GTE:
            return node_value >= value
        elif operator == self.OP_LT:
            return node_value < value
        elif operator == self.OP_LTE:
            return node_value <= value
        elif operator == self.OP_CONTAINS:
            return value in node_value
        elif operator == self.OP_NCONTAINS:
            return value not in node_value
        else:
            raise JobSpecInvalidReqOperator(operator)

    def get_node_value(self, name: str):
        expression = jsonpath_ng.parse(name)
        results = expression.find(self.metadata_dict)
        if len(results):
            return results[0].value

        return None
