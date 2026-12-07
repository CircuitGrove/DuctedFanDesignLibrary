
#///////////////////////////////////////////////
# 	
#    Turbomachinery Design Library (Python/Blender)
#    Copyright (C) 2013, 2026  André Roy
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
import bmesh
import contextlib
import functools
import inspect
import math
import mathutils

#The builders find their parts by name and delete by name ("Cube",
#"Cylinder", "duct", "Base" ...). So that this can never hit something
#of the user's, everything already in the file is moved out of the way
#under a temporary name while a builder runs, then given its name back.
_OUTPUT = "ddfl_output"   #the name the builder gave a finished part
_NAMED = "ddfl_name"      #the name the part ended up with
_building = False

def _local(blocks):
    return [b for b in blocks if b.library is None]

def _removeObject(ob):
    mesh = ob.data
    bpy.data.objects.remove(ob)
    if mesh is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)

@contextlib.contextmanager
def ProtectUserData(replaces=()):
    """Run a builder without touching objects or meshes already in the
    file. Parts an earlier run made under a name in `replaces` are
    replaced, unless they have been renamed since."""
    global _building
    if _building:   #a builder called by another builder
        yield
        return
    if bpy.context.object is not None and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    for ob in _local(bpy.data.objects):
        if ob.get(_OUTPUT) in replaces and ob.get(_NAMED) == ob.name:
            _removeObject(ob)

    kept = []
    for i, block in enumerate(_local(bpy.data.objects) + _local(bpy.data.meshes)):
        kept.append((block, block.name))
        block.name = "~ddfl_keep~%d" % i
    oldObjects = {b.as_pointer() for b in bpy.data.objects}
    oldMeshes = {b.as_pointer() for b in bpy.data.meshes}

    _building = True
    finished = False
    try:
        yield
        finished = True
    finally:
        _building = False
        newObjects = [b for b in bpy.data.objects if b.as_pointer() not in oldObjects]
        if not finished:    #don't leave half-built parts behind
            for ob in newObjects:
                _removeObject(ob)
            newObjects = []
        newMeshes = [b for b in bpy.data.meshes if b.as_pointer() not in oldMeshes]
        made = []
        for i, block in enumerate(newObjects + newMeshes):
            made.append((block, block.name))
            block.name = "~ddfl_new~%d" % i
        #The user's names go back first, so a clash gives the new part
        #the ".001" suffix, never the user's object.
        for block, name in kept:
            block.name = name
        for block, name in made:
            block.name = name
        for block, name in made[:len(newObjects)]:
            block[_OUTPUT] = name
            block[_NAMED] = block.name

def ProtectsUserData(replaces):
    """Decorator form. `replaces` is given the builder's arguments and
    returns the names of the parts that a new run replaces."""
    def decorate(builder):
        signature = inspect.signature(builder)
        @functools.wraps(builder)
        def protected(*args, **kwargs):
            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()
            with ProtectUserData(replaces(bound.arguments)):
                return builder(*args, **kwargs)
        return protected
    return decorate

def interp1d(x1,x2,y1,y2,x):

    return y1-((y1-y2)/(x1-x2))*(x1-x) 
    
def DeleteMesh(name):
    
    if name in bpy.data.objects:        
        ob = bpy.data.objects[name]
        #Port note: objects can live in nested collections, so unlink from
        #every collection that contains them (scene.collection.objects
        #alone would miss e.g. the startup file's "Cube").
        for coll in ob.users_collection:
            coll.objects.unlink(ob)
        bpy.data.objects.remove(ob)
    if name in bpy.data.meshes:
        mesh = bpy.data.meshes[name]
        bpy.data.meshes.remove(mesh)
 
def createMesh(name, origin, verts, edges, faces):
    
    # remove mesh Cube
    DeleteMesh(name)
    
    # Create mesh and object
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    ob.location = origin
    ob.show_name = True
    # Link object to scene
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob
 
    # Create mesh from given verts, edges, faces. Either edges or
    # faces should be [], or you ask for problems
    me.from_pydata(verts, edges, faces)
 
    # Update mesh with new data
    me.update(calc_edges=True)
    return ob

def SelectOnly(name):
    #Select and activates only the object with the name name.
    
    #Deselect All
    bpy.ops.object.select_all(action='DESELECT')
        
    #grab object 1 and select it
    obj1 = bpy.data.objects[name]
    bpy.context.view_layer.objects.active=obj1
    obj1.select_set(True)
def MoveObject(name,deltaLocation):
    #name is a string
    #deltaLocation is a vector

	#bpy.data.objects[name].delta_location += deltaLocation
	bpy.data.objects[name].matrix_world[0][3] += deltaLocation[0]
	bpy.data.objects[name].matrix_world[1][3] += deltaLocation[1]
	bpy.data.objects[name].matrix_world[2][3] += deltaLocation[2]
	bpy.context.view_layer.update()
	bpy.data.meshes[name].update()
	
      
def RotateObject(name,deltaOrientation):    
    #name is a string
    #deltaLocation is a vector
    bpy.data.objects[name].delta_rotation_euler.x += deltaOrientation.x
    bpy.data.objects[name].delta_rotation_euler.y += deltaOrientation.y
    bpy.data.objects[name].delta_rotation_euler.z += deltaOrientation.z
def BooleanMesh(name1,name2,boolType,boolDel2):
    
    #Select name1
    SelectOnly(name1)
    
    #Boolean the two  
    bpy.ops.object.modifier_add(type='BOOLEAN')
    bpy.context.object.modifiers["Boolean"].object = bpy.data.objects[name2]
    bpy.context.object.modifiers["Boolean"].operation = boolType
    bpy.ops.object.modifier_apply(modifier="Boolean")
    
    if(boolDel2):
        DeleteMesh(name2)
        
def ConvexHull(listOfMeshes):
	#Port note: the scipy.spatial.ConvexHull this used to call is gone --
	#Blender's Python does not ship scipy -- so the hull is computed with
	#bmesh.ops.convex_hull instead, which also gives correctly outward-facing
	#faces (the old normal-vs-origin heuristic is no longer needed).
	bm = bmesh.new()
	
	#Cycle through all the objects we want to use to form a convex hull
	for obName in listOfMeshes:
		ob = bpy.data.objects[obName]
		me = bpy.data.meshes[obName]
		mat = ob.matrix_world
		#Store all the verts in one contiguous array
		for v in me.vertices:
			bm.verts.new(mat@v.co)
	
	#find the convex hull of the verts
	bm.verts.ensure_lookup_table()
	bmesh.ops.convex_hull(bm, input=list(bm.verts), use_existing_faces=False)
	
	#strip the verts that are not part of the hull
	innerVerts = [v for v in bm.verts if not v.link_faces]
	if(innerVerts):
		bmesh.ops.delete(bm, geom=innerVerts, context='VERTS')
	
	#create the geometry and update
	mesh = bpy.data.meshes.new(name='Convex Hull')
	bm.to_mesh(mesh)
	bm.free()
	ob = bpy.data.objects.new('Convex Hull',mesh)
	scn = bpy.context.scene
	scn.collection.objects.link(ob)
	bpy.context.view_layer.objects.active=ob
	mesh.update(calc_edges=True)
	
def CalcNorm(vert1,vert2,vert3):

	edge1 = vert2-vert1
	edge2 = vert3-vert1
	
	norm = CrossProd(edge1,edge2)
	return norm

def CrossProd(a, b):
    c = [a[1]*b[2] - a[2]*b[1],
         a[2]*b[0] - a[0]*b[2],
         a[0]*b[1] - a[1]*b[0]]

    return c	
def ShiftVerts(name,displacement):
    
    for v in bpy.data.objects[name].data.vertices:
        v.co += displacement               
def ScaleVerts(name,scaleX,scaleY,scaleZ):
        
    sX = mathutils.Matrix.Scale(scaleX,3,(1,0,0))
    sY = mathutils.Matrix.Scale(scaleY,3,(0,1,0))
    sZ = mathutils.Matrix.Scale(scaleZ,3,(0,0,1))
    for v in bpy.data.objects[name].data.vertices:
        v.co = sX@v.co
        v.co = sY@v.co
        v.co = sZ@v.co
def DrawBox(name, length,width,height):
    
    #delete any existing mesh
    DeleteMesh("Cube")
    
    #add cube
    bpy.ops.mesh.primitive_cube_add()        
     
    #Rename Cube 
    cube = bpy.data.objects["Cube"]
    cube.name = name
    cube.data.name = name
    
    #Create a unit cube
    ScaleVerts(name,0.5*length,0.5*width,0.5*height)
def DrawSphere(name,od,res):
    DeleteMesh("Sphere")
    
    #Port note: the size= parameter was renamed radius= in Blender 5.x.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=res,ring_count=res,radius=od/2)
    #Rename Cube 
    sphere = bpy.data.objects["Sphere"]
    sphere.name = name
    sphere.data.name = name    
def DrawCylinder(name,od,id,h,res):
    
    if(od < id):
        print("Error: EDFLibrary.DrawCylinder() - od<id.  OD: "+str(od)+", ID: "+str(id))
    
    bpy.ops.mesh.primitive_cylinder_add(vertices=res,radius=od/2,depth=h,location=(0,0,0)) 
    cyl = bpy.data.objects["Cylinder"]
    cyl.name = name
    cyl.data.name = name
    
    

    if(id != 0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=res,radius=id/2,depth=h+1,location=(0,0,0)) 
        cyl2 = bpy.data.objects["Cylinder"]
        cyl2.name = name+".hole"
        cyl2.data.name = name+".hole"
        
        
       
        
        
        
        #Boolean difference the mesh
        BooleanMesh(name,name+".hole","DIFFERENCE",True)
         