from models.employee import find_by_employee_id, find_by_id


class TestFindByEmployeeId:
    def test_find_by_employee_id_found(self, seed_db):
        result = find_by_employee_id('10001', seed_db)
        assert result is not None
        assert result['name'] == '张三'
        assert result['employee_id'] == '10001'

    def test_find_by_employee_id_not_found(self, seed_db):
        result = find_by_employee_id('99999', seed_db)
        assert result is None


class TestFindById:
    def test_find_by_id_found(self, seed_db):
        result = find_by_id(1, seed_db)
        assert result is not None
        assert result['employee_id'] == '10001'
        assert result['name'] == '张三'

    def test_find_by_id_not_found(self, seed_db):
        result = find_by_id(999, seed_db)
        assert result is None
