import os
import yaml

def load_templates(templates_dir):
    """
    Load all templates from the given directory.
    Expected structure:
    templates_dir/
      template.yaml
      sql_examples/
        PostgreSQL.yaml
        MySQL.yaml
        ...
    """
    templates = {
        'base': {},
        'sql_examples': {}
    }

    base_file = os.path.join(templates_dir, 'template.yaml')
    if os.path.exists(base_file):
        with open(base_file, 'r', encoding='utf-8') as f:
            templates['base'] = yaml.safe_load(f)

    sql_dir = os.path.join(templates_dir, 'sql_examples')
    if os.path.exists(sql_dir):
        for filename in os.listdir(sql_dir):
            if filename.endswith('.yaml'):
                db_type = filename.replace('.yaml', '')
                with open(os.path.join(sql_dir, filename), 'r', encoding='utf-8') as f:
                    content = yaml.safe_load(f)
                    if content and 'template' in content:
                        templates['sql_examples'][db_type] = content['template']
                    else:
                        templates['sql_examples'][db_type] = content

    return templates
