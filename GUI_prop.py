#///////////////////////////////////////////////
# 	
#    Turbomachinery Design Library (Python/Blender)
#    Copyright (C) 2014, 2026  André Roy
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
#    To contribute or get in touch: https://github.com/CircuitGrove/DuctedFanDesignLibrary
#
#//////////////////////////////////////////////
# 	
#   
#
#	
#
#///////////////////////////////////////////////

import bpy
import math
import mathutils

from . import DLUtils
from . import TurboMachLib
from . import PropLibrary

class DrawProp(bpy.types.Operator):
    bl_idname = "draw.prop"
    bl_label = "Draw Propellor"

    def execute(self, context):
        
        
       
        
        propellerProps = PropLibrary.PropellerProps()
       
        propellerProps.Standard()
        
        PropLibrary.Propeller(propName="test",propDia=7*25.4,pitch=4*25.4,\
        hubHeight=8.5,hubDia=13,axleDia=5.2,\
		PropellerProps=propellerProps,\
        bladeTransition=30,nspan=20,npts=20,nBlades=2)
        
        return {'FINISHED'}
        
        

class CustomPanel(bpy.types.Panel):
    """A Custom Panel"""
    #Port note: explicit bl_idname required -- without one both GUI
    #panels default to "CustomPanel" and clash.
    bl_idname = "VIEW3D_PT_ducted_fan_prop"
    bl_label = "Propeller Design Library"
    bl_space_type = 'VIEW_3D'
    #Port note: the 'TOOLS' region type is gone in Blender 5.x -- panels now
    #live in the sidebar ('UI') under a category.
    bl_region_type = 'UI'
    bl_category = "Propeller"
    
    
    def draw(self,context):
        layout = self.layout
        ###################################################
               
        row = layout.row()
        row.prop(context.scene,"propName")
        row = layout.row()
        row.operator("draw.prop")

def register():        

###########
## Prop Properties
##########

    bpy.types.Scene.propName = bpy.props.StringProperty(
            name="Propellor Name",
            description="Name to assign to the Propellor object and mesh",
            default="Propellor")


    
    bpy.utils.register_class(DrawProp)
    bpy.utils.register_class(CustomPanel)

def unregister():
    #Port note: see GUI_DuctedFan.unregister() -- the original leaked
    #the operator and the Scene property; removing them here is the one
    #behavior this port adds beyond the API port.
    #Reverse order of register(); register() itself is unchanged.
    bpy.utils.unregister_class(CustomPanel)
    bpy.utils.unregister_class(DrawProp)
    if hasattr(bpy.types.Scene, "propName"):
        delattr(bpy.types.Scene, "propName")
 
if __name__ == "__main__":
    register()       



