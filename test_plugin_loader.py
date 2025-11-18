# tests/test_plugin_loader.py
"""
Unit tests for the Plugin Loader component.
"""

import pytest
from app.core.plugin_loader import PluginLoader
from app.core.task_base import TaskBase


@pytest.fixture
def plugin_loader():
    """Create a plugin loader instance."""
    return PluginLoader()


def test_plugin_loader_initialization(plugin_loader):
    """Test plugin loader initializes correctly."""
    assert plugin_loader.plugin_dir is not None
    assert isinstance(plugin_loader.tasks, dict)


def test_plugin_discovery(plugin_loader):
    """Test that plugins are discovered from plugins directory."""
    tasks = plugin_loader.list_tasks()
    
    # Should find at least the sample_task plugin
    assert len(tasks) > 0
    
    # Check for sample_task
    assert any(t['module_name'] == 'sample_task' for t in tasks)


def test_list_tasks(plugin_loader):
    """Test list_tasks returns correct format."""
    tasks = plugin_loader.list_tasks()
    
    for task in tasks:
        assert 'module_name' in task
        assert 'name' in task
        assert 'class_name' in task


def test_get_task_instance(plugin_loader):
    """Test getting a task instance."""
    # Get instance of sample_task
    task = plugin_loader.get_task_instance('sample_task')
    
    assert task is not None
    assert isinstance(task, TaskBase)
    assert hasattr(task, 'run')
    assert callable(task.run)


def test_get_invalid_task(plugin_loader):
    """Test getting a nonexistent task raises ValueError."""
    with pytest.raises(ValueError, match="Task .* not found"):
        plugin_loader.get_task_instance('nonexistent_task')


def test_task_has_name_attribute(plugin_loader):
    """Test that loaded tasks have name attribute."""
    tasks = plugin_loader.list_tasks()
    
    for task_info in tasks:
        module_name = task_info['module_name']
        task_instance = plugin_loader.get_task_instance(module_name)
        
        # Should have name attribute
        assert hasattr(task_instance, 'name')
        assert isinstance(task_instance.name, str)


def test_task_run_method_exists(plugin_loader):
    """Test that all loaded tasks have run method."""
    tasks = plugin_loader.list_tasks()
    
    for task_info in tasks:
        module_name = task_info['module_name']
        task_instance = plugin_loader.get_task_instance(module_name)
        
        # Should have run method
        assert hasattr(task_instance, 'run')
        assert callable(task_instance.run)


def test_multiple_instances(plugin_loader):
    """Test that get_task_instance returns new instances."""
    instance1 = plugin_loader.get_task_instance('sample_task')
    instance2 = plugin_loader.get_task_instance('sample_task')
    
    # Should be different instances
    assert instance1 is not instance2
    
    # But same type
    assert type(instance1) == type(instance2)


def test_plugin_loader_caches_classes(plugin_loader):
    """Test that plugin loader caches task classes."""
    # Get the class from internal cache
    task_class = plugin_loader.tasks.get('sample_task')
    
    assert task_class is not None
    assert issubclass(task_class, TaskBase)


def test_task_execution(plugin_loader):
    """Test that loaded tasks can actually execute."""
    task = plugin_loader.get_task_instance('sample_task')
    
    # Should be able to run without errors
    result = task.run()
    
    # Should return something
    assert result is not None
