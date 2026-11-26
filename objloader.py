"""Lector OBJ/MTL simple para OpenGL fijo (Pygame + PyOpenGL)."""
import os
import pygame
from OpenGL.GL import *


class OBJ:
    def __init__(self, filename, swapyz=False):
        self.vertices = []
        self.normals = []
        self.texcoords = []
        self.faces = []
        self.mtl = {}
        self.gl_list = 0
        dirname = os.path.dirname(filename)
        material = None

        for line in open(filename, encoding='utf-8'):
            values = line.split()
            if not values or values[0].startswith('#'):
                continue
            key = values[0]
            if key in ('v', 'vn'):
                p = list(map(float, values[1:4]))
                if swapyz:
                    p[1], p[2] = p[2], p[1]
                if key == 'v':
                    self.vertices.append(p)
                else:
                    self.normals.append(p)
            elif key == 'vt':
                self.texcoords.append(list(map(float, values[1:3])))
            elif key == 'mtllib':
                self.mtl.update(self.loadMaterial(os.path.join(dirname, ' '.join(values[1:]))))
            elif key in ('usemtl','usemat'):
                material = values[1]
            elif key == 'f':
                face=[]; tex=[]; norms=[]
                for item in values[1:]:
                    nums = item.split('/')
                    face.append(int(nums[0]))
                    tex.append(int(nums[1]) if len(nums)>1 and nums[1] else 0)
                    norms.append(int(nums[2]) if len(nums)>2 and nums[2] else 0)
                self.faces.append((face,norms,tex,material))
        self.generate()

    @staticmethod
    def loadTexture(imagefile):
        surf = pygame.image.load(imagefile).convert_alpha()
        data = pygame.image.tostring(surf, 'RGBA', True)
        w,h = surf.get_size()
        texid = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D,texid)
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT)
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,data)
        glBindTexture(GL_TEXTURE_2D,0)
        return texid

    @classmethod
    def loadMaterial(cls,filename):
        result={}; mat=None; dirname=os.path.dirname(filename)
        for line in open(filename, encoding='utf-8'):
            values=line.split()
            if not values or values[0].startswith('#'):
                continue
            if values[0]=='newmtl':
                mat=result[values[1]]={}
            elif mat is None:
                continue
            elif values[0]=='map_Kd':
                name=' '.join(values[1:]).replace('\\','/')
                filepath=os.path.join(dirname,name)
                mat['texture_Kd']=cls.loadTexture(filepath)
            else:
                try:
                    mat[values[0]]=list(map(float,values[1:]))
                except ValueError:
                    pass
        return result

    def generate(self):
        self.gl_list = glGenLists(1)
        glNewList(self.gl_list, GL_COMPILE)
        current_material = None
        drawing = False
        glDisable(GL_TEXTURE_2D)

        for verts, norms, tex, material in self.faces:
            if material != current_material or not drawing:
                if drawing:
                    glEnd()
                current_material = material
                mtl = self.mtl.get(material, {})
                if 'texture_Kd' in mtl:
                    glEnable(GL_TEXTURE_2D)
                    glBindTexture(GL_TEXTURE_2D, mtl['texture_Kd'])
                    glColor3f(1, 1, 1)
                else:
                    glDisable(GL_TEXTURE_2D)
                    r,g,b = mtl.get('Kd', [.8,.8,.8])[:3]
                    glColor3f(r,g,b)
                if material in ('WindowLit', 'LanternGlass'):
                    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (.35,.24,.12,1))
                else:
                    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0,0,0,1))
                glBegin(GL_TRIANGLES)
                drawing = True

            # Convertimos cada cara de 3 o mas vertices en triangulos.
            # Asi se dibuja todo el material en un solo grupo.
            for i in range(1, len(verts)-1):
                for j in (0,i,i+1):
                    if norms[j]:
                        glNormal3fv(self.normals[norms[j]-1])
                    if tex[j]:
                        glTexCoord2fv(self.texcoords[tex[j]-1])
                    glVertex3fv(self.vertices[verts[j]-1])
        if drawing:
            glEnd()
        glDisable(GL_TEXTURE_2D)
        glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0,0,0,1))
        glEndList()

    def render(self):
        glCallList(self.gl_list)

    def free(self):
        glDeleteLists(self.gl_list,1)
