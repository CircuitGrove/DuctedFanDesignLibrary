#///////////////////////////////////////////////
#
#    Turbomachinery Design Library (Python/Blender)
#    Copyright (C) 2014  Circuit Grove
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
#//////////////////////////////////////////////

"""Ducted Fan Design Library -- Blender 5.x extension entry point.

register()/unregister() delegate to the two GUI modules, which is all
the extension system needs. unregister() calls them in reverse order
of register(); each GUI module's unregister() removes everything its
register() added (panels, operators, Scene properties), so the
extension can be toggled off and on again within one session.
"""

from . import GUI_DuctedFan
from . import GUI_prop


def register():
    GUI_DuctedFan.register()
    GUI_prop.register()


def unregister():
    # Reverse order of register(): GUI_prop.register() ran second, so
    # its unregister() runs first.
    GUI_prop.unregister()
    GUI_DuctedFan.unregister()