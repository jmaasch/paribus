{{ fullname | escape | underline }}

.. currentmodule:: {{ module }}

.. autoclass:: {{ objname }}
   :members:
   :undoc-members:{% if "to_json" in members %}
   :inherited-members:{% endif %}
