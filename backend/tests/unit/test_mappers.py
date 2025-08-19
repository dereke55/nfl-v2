import pytest
from datetime import datetime
from nfl_analyzer.mappers.base import (
    MappingRule, MappingConfig, DataMapper, MapperRegistry
)
from nfl_analyzer.mappers.field_mappings import (
    normalize_team_code, normalize_position, parse_height,
    parse_weight, parse_date, normalize_game_type
)


class TestFieldMappings:
    def test_normalize_team_code(self):
        assert normalize_team_code("TB") == "TB"
        assert normalize_team_code("TAM") == "TB"
        assert normalize_team_code("TBB") == "TB"
        assert normalize_team_code("KC") == "KC"
        assert normalize_team_code("KAN") == "KC"
        assert normalize_team_code("LA") == "LAR"  # Assuming Rams
        assert normalize_team_code("LAR") == "LAR"
        assert normalize_team_code("LAC") == "LAC"
    
    def test_normalize_position(self):
        assert normalize_position("Quarterback") == "QB"
        assert normalize_position("QB") == "QB"
        assert normalize_position("Running Back") == "RB"
        assert normalize_position("RB") == "RB"
        assert normalize_position("Wide Receiver") == "WR"
        assert normalize_position("WR") == "WR"
        assert normalize_position("Tight End") == "TE"
        assert normalize_position("Linebacker") == "LB"
        assert normalize_position("Defensive Back") == "DB"
        assert normalize_position("Unknown") == "Unknown"
    
    def test_parse_height(self):
        assert parse_height("6-2") == 74  # 6'2" = 74 inches
        assert parse_height("6'2\"") == 74
        assert parse_height("74") == 74
        assert parse_height("5-11") == 71
        assert parse_height("6-0") == 72
        assert parse_height("invalid") is None
    
    def test_parse_weight(self):
        assert parse_weight("230") == 230
        assert parse_weight("230 lbs") == 230
        assert parse_weight("230lbs") == 230
        assert parse_weight("230 pounds") == 230
        assert parse_weight("invalid") is None
    
    def test_parse_date(self):
        # Test various date formats
        date1 = parse_date("2024-01-15")
        assert date1.year == 2024
        assert date1.month == 1
        assert date1.day == 15
        
        date2 = parse_date("01/15/2024")
        assert date2.year == 2024
        assert date2.month == 1
        assert date2.day == 15
        
        date3 = parse_date("January 15, 2024")
        assert date3 is not None
        
        assert parse_date("invalid") is None
    
    def test_normalize_game_type(self):
        assert normalize_game_type("Regular Season") == "regular"
        assert normalize_game_type("REG") == "regular"
        assert normalize_game_type("Playoffs") == "playoff"
        assert normalize_game_type("POST") == "playoff"
        assert normalize_game_type("Preseason") == "preseason"
        assert normalize_game_type("PRE") == "preseason"
        assert normalize_game_type("Unknown") == "Unknown"


class TestMappingRule:
    def test_simple_mapping(self):
        rule = MappingRule(
            source_field="team_name",
            target_field="name",
            transform=lambda x: x.upper()
        )
        
        result = rule.apply({"team_name": "Chiefs"})
        assert result == "CHIEFS"
    
    def test_mapping_with_default(self):
        rule = MappingRule(
            source_field="missing_field",
            target_field="target",
            default="N/A"
        )
        
        result = rule.apply({})
        assert result == "N/A"
    
    def test_required_field_missing(self):
        rule = MappingRule(
            source_field="required_field",
            target_field="target",
            required=True
        )
        
        with pytest.raises(ValueError, match="Required field"):
            rule.apply({})
    
    def test_validation(self):
        def validate_positive(value):
            return value > 0
        
        rule = MappingRule(
            source_field="score",
            target_field="points",
            validation=validate_positive
        )
        
        # Valid value
        result = rule.apply({"score": 24})
        assert result == 24
        
        # Invalid value
        with pytest.raises(ValueError, match="Validation failed"):
            rule.apply({"score": -5})


class TestMappingConfig:
    def test_mapping_config(self):
        config = MappingConfig(
            source="test_source",
            target="test_model",
            rules=[
                MappingRule("field1", "target1"),
                MappingRule("field2", "target2", transform=str.upper),
                MappingRule("field3", "target3", default="default")
            ]
        )
        
        assert config.source == "test_source"
        assert config.target == "test_model"
        assert len(config.rules) == 3


class TestDataMapper:
    def test_map_single_record(self):
        config = MappingConfig(
            source="test",
            target="model",
            rules=[
                MappingRule("name", "team_name", transform=str.upper),
                MappingRule("city", "team_city"),
                MappingRule("state", "team_state", default="Unknown")
            ]
        )
        
        mapper = DataMapper(config)
        
        source_data = {
            "name": "Chiefs",
            "city": "Kansas City"
        }
        
        result = mapper.map(source_data)
        
        assert result["team_name"] == "CHIEFS"
        assert result["team_city"] == "Kansas City"
        assert result["team_state"] == "Unknown"
    
    def test_map_multiple_records(self):
        config = MappingConfig(
            source="test",
            target="model",
            rules=[
                MappingRule("id", "id", transform=int),
                MappingRule("value", "value", transform=lambda x: x * 2)
            ]
        )
        
        mapper = DataMapper(config)
        
        source_data = [
            {"id": "1", "value": 10},
            {"id": "2", "value": 20},
            {"id": "3", "value": 30}
        ]
        
        results = mapper.map_many(source_data)
        
        assert len(results) == 3
        assert results[0]["id"] == 1
        assert results[0]["value"] == 20
        assert results[1]["value"] == 40
        assert results[2]["value"] == 60
    
    def test_error_handling(self):
        config = MappingConfig(
            source="test",
            target="model",
            rules=[
                MappingRule("required", "target", required=True)
            ]
        )
        
        mapper = DataMapper(config)
        
        # Single record error
        with pytest.raises(ValueError):
            mapper.map({})
        
        # Multiple records with error handling
        source_data = [
            {"required": "value1"},
            {},  # Missing required field
            {"required": "value2"}
        ]
        
        results = mapper.map_many(source_data, skip_errors=True)
        assert len(results) == 2  # Only valid records


class TestMapperRegistry:
    def test_register_and_get_mapper(self):
        registry = MapperRegistry()
        
        config = MappingConfig(
            source="espn",
            target="team",
            rules=[MappingRule("name", "team_name")]
        )
        
        mapper = DataMapper(config)
        registry.register("espn", "team", mapper)
        
        retrieved = registry.get_mapper("espn", "team")
        assert retrieved is mapper
    
    def test_get_nonexistent_mapper(self):
        registry = MapperRegistry()
        
        mapper = registry.get_mapper("nonexistent", "target")
        assert mapper is None
    
    def test_list_mappers(self):
        registry = MapperRegistry()
        
        config1 = MappingConfig("source1", "target1", [])
        config2 = MappingConfig("source2", "target1", [])
        config3 = MappingConfig("source1", "target2", [])
        
        registry.register("source1", "target1", DataMapper(config1))
        registry.register("source2", "target1", DataMapper(config2))
        registry.register("source1", "target2", DataMapper(config3))
        
        mappers = registry.list_mappers()
        assert len(mappers) == 3
        assert ("source1", "target1") in mappers
        assert ("source2", "target1") in mappers
        assert ("source1", "target2") in mappers