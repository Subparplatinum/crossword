import sys

from crossword import *

#We can model this sort of problem as a constraint satisfaction problem.
#Each sequence of squares is one variable, for which we need to decide on its value (which word in the domain of possible words will fill in that sequence).

#Each variable is defined by four values:
#the row it begins on (its i value),
#the column it begins on (its j value),
#the direction of the word (either down or across),
#and the length of the word.
#Variable 1, for example, would be a variable represented by a row of 1 (assuming 0 indexed counting from the top),
#a column of 1 (also assuming 0 indexed counting from the left), a direction of across, and a length of 4.

class CrosswordCreator():

    def __init__(self, crossword):
        """
        Create new CSP crossword generate.
        """
        self.crossword = crossword
        self.domains = {
            var: self.crossword.words.copy()
            for var in self.crossword.variables
        }

    def letter_grid(self, assignment):
        """
        Return 2D array representing a given assignment.
        """
        letters = [
            [None for _ in range(self.crossword.width)]
            for _ in range(self.crossword.height)
        ]
        for variable, word in assignment.items():
            direction = variable.direction
            for k in range(len(word)):
                i = variable.i + (k if direction == Variable.DOWN else 0)
                j = variable.j + (k if direction == Variable.ACROSS else 0)
                letters[i][j] = word[k]
        return letters

    def print(self, assignment):
        """
        Print crossword assignment to the terminal.
        """
        letters = self.letter_grid(assignment)
        for i in range(self.crossword.height):
            for j in range(self.crossword.width):
                if self.crossword.structure[i][j]:
                    print(letters[i][j] or " ", end="")
                else:
                    print("█", end="")
            print()

    def save(self, assignment, filename):
        """
        Save crossword assignment to an image file.
        """
        from PIL import Image, ImageDraw, ImageFont
        cell_size = 100
        cell_border = 2
        interior_size = cell_size - 2 * cell_border
        letters = self.letter_grid(assignment)

        # Create a blank canvas
        img = Image.new(
            "RGBA",
            (self.crossword.width * cell_size,
             self.crossword.height * cell_size),
            "black"
        )
        font = ImageFont.truetype("assets/fonts/OpenSans-Regular.ttf", 80)
        draw = ImageDraw.Draw(img)

        for i in range(self.crossword.height):
            for j in range(self.crossword.width):

                rect = [
                    (j * cell_size + cell_border,
                     i * cell_size + cell_border),
                    ((j + 1) * cell_size - cell_border,
                     (i + 1) * cell_size - cell_border)
                ]
                if self.crossword.structure[i][j]:
                    draw.rectangle(rect, fill="white")
                    if letters[i][j]:
                        _, _, w, h = draw.textbbox((0, 0), letters[i][j], font=font)
                        draw.text(
                            (rect[0][0] + ((interior_size - w) / 2),
                             rect[0][1] + ((interior_size - h) / 2) - 10),
                            letters[i][j], fill="black", font=font
                        )

        img.save(filename)

    def solve(self):
        """
        Enforce node and arc consistency, and then solve the CSP.
        """
        self.enforce_node_consistency()
        self.ac3()
        return self.backtrack(dict())

    def enforce_node_consistency(self):
        """
        Update `self.domains` such that each variable is node-consistent.
        (Remove any values that are inconsistent with a variable's unary
         constraints; in this case, the length of the word.)
        """
        #self.domains is a dictionary of every possible word, mapped to every possible function
        #now, these functions have constraints (how long the words can be)
        #This function has to update self.domains to ensure that all words are not too long

        for var in self.domains:
            # The variable's length constraint (e.g., the number of letters needed)
            var_length = var.length
        
            # Filter out words from the domain that do not match the length of the variable
            self.domains[var] = {word for word in self.domains[var] if len(word) == var_length}

    def revise(self, x, y):
        """
        Make variable `x` arc consistent with variable `y`.
        To do so, remove values from `self.domains[x]` for which there is no
        possible corresponding value for `y` in `self.domains[y]`.

        Return True if a revision was made to the domain of `x`; return
        False if no revision was made.
        """
        revised = False
        overlap = self.crossword.overlaps[x, y]

        if overlap is not None:
            i, j = overlap

            # We will collect values that should be removed
            valuesToRemove = []

            for value_x in self.domains[x]:
                # Check if there is any value_y in domain[y] such that they satisfy the constraint
                #This actually looks over the letters to see if they are the same
                if not any(value_x[i] == value_y[j] for value_y in self.domains[y]):
                    #if they are not,
                    valuesToRemove.append(value_x)

            # Remove the values that are inconsistent
            for value_x in valuesToRemove:
                self.domains[x].remove(value_x)
                revised = True

        return revised

    def ac3(self, arcs=None):
        """
        Update `self.domains` such that each variable is arc consistent.
        If `arcs` is None, begin with initial list of all arcs in the problem.
        Otherwise, use `arcs` as the initial list of arcs to make consistent.

        Return True if arc consistency is enforced and no domains are empty;
        return False if one or more domains end up empty.
        """

        if arcs is None:
            arcs = [(xi, xj) for xi in self.crossword.variables for xj in self.crossword.neighbors(xi)]
        else:
            arcs = list(arcs)

        while arcs:
            (xi, xj) = arcs.pop(0)

            # If the domain of xi is reduced, make sure the arc consistency holds
            if self.revise(xi, xj):
                if not self.domains[xi]:  # If the domain of xi is empty, return False
                    return False
                # Add all arcs (xk, xi) where xk is a neighbor of xi and not equal to xj
                for xk in self.crossword.neighbors(xi):
                    if xk != xj:
                        arcs.append((xk, xi))

        return True            
        

    def assignment_complete(self, assignment):
        """
        Return True if `assignment` is complete (i.e., assigns a value to each
        crossword variable); return False otherwise.
        """
        #The assignment is incomplete when it doesnt contain every variable
        
        # Assuming `self.variables` contains all the crossword variables
        for variable in self.domains:
            # Check if the variable is in the assignment and has a non-empty value
            if variable not in assignment or assignment[variable] is None or assignment[variable] == "":
                return False
        
        return True
            

    def consistent(self, assignment):
        """
        Return True if `assignment` is consistent (i.e., words fit in crossword
        puzzle without conflicting characters); return False otherwise.
        """
        #An assignment is a dictionary where the keys are Variable objects and the values are strings representing the words those variables will take on.
        #Note that the assignment may not be complete: not all variables will necessarily be present in the assignment.
        #An assignment is consistent if it satisfies all of the constraints of the problem:
        #that is to say, all values are distinct, every value is the correct length, and there are no conflicts between neighboring variables (neighboring variables are overlapping variables.

        # 1. All values must be distinct
        assigned_values = list(assignment.values())
        #This works bc sets cant contain duplicate items
        if len(assigned_values) != len(set(assigned_values)):
            return False

        # 2. Every value must be the correct length
        for variable, value in assignment.items():
            if len(value) != variable.length:
                return False

        # 3. No conflicts between neighboring variables
        #look over every variable in assignment
        for variable in assignment:
            #look over every neighbor to that variable
            for neighbor in self.crossword.neighbors(variable):
                #if that neighbor is also in assignment
                if neighbor in assignment:
                    #check if theres an overlap
                    overlap = self.crossword.overlaps[variable, neighbor]
                    #if there is...
                    if overlap:
                        i, j = overlap
                        #check if there is a conflict, which would make the assignment inconsistent 
                        if assignment[variable][i] != assignment[neighbor][j]:
                            return False

        
        # If all constraints are satisfied, return True
        return True
                    

    def order_domain_values(self, var, assignment):
        """
        Return a list of values in the domain of `var`, in order by
        the number of values they rule out for neighboring variables.
        The first value in the list, for example, should be the one
        that rules out the fewest values among the neighbors of `var`.
        """
        #Recall that the least-constraining values heuristic is computed as the number of values ruled out for neighboring unassigned variables.
        #That is to say, if assigning var to a particular value results in eliminating n possible choices for neighboring variables, you should order your results in ascending order of n.

        def count_conflicts(value):
            """
            Helper function to count the number of conflicts this value 
            would create for neighboring variables.
            """
            #KEEP AN EYE ON THIS
            conflict_count = 0
            #for all neighbors of the variable
            for neighbor in self.crossword.neighbors(var):
                #if neighbor not in assignment:
                overlap = self.crossword.overlaps[var, neighbor]
                
                if overlap:
                    i, j = overlap
                    #if self.domains[var][i] != self.domains[neighbor][j]:
                    if any(value[i] == neighborValue[j] for neighborValue in self.domains[neighbor]):
                        conflict_count += 1
            return conflict_count
                        

        # Order the values in the domain of `var` by the number of conflicts they cause
        return sorted(self.domains[var], key=count_conflicts)

        

    def select_unassigned_variable(self, assignment):
        """
        Return an unassigned variable not already part of `assignment`.
        Choose the variable with the minimum number of remaining values
        in its domain. If there is a tie, choose the variable with the highest
        degree. If there is a tie, any of the tied variables are acceptable
        return values.
        """
        #order variables based on the length of their domain
        def domain_len(value):
            return len(self.domains[value])
        
        orderedDomains = []
        for variable in self.domains:
            orderedDomains.append(variable)
            
        orderedDomains.sort(key=domain_len)
        
        for variable in orderedDomains:
                if variable not in assignment:
                    return variable
        return None

    def backtrack(self, assignment):
        """
        Using Backtracking Search, take as input a partial assignment for the
        crossword and return a complete assignment if possible to do so.

        `assignment` is a mapping from variables (keys) to words (values).

        If no assignment is possible, return None.
        """

        #If it is possible to generate a satisfactory crossword puzzle, your function should return the complete assignment:
        #a dictionary where each variable is a key and the value is the word that the variable should take on.
        #If no satisfying assignment is possible, the function should return None.


        # Base case: If the assignment is complete, return it
        if self.assignment_complete(assignment):
            return assignment

        # Select an unassigned variable (not yet in assignment)
        unassigned_var = None
        for variable in self.domains:
            if variable not in assignment:
                unassigned_var = variable
                break

        # If all variables are assigned, we should have returned from base case
        if unassigned_var is None:
            return assignment

        # Try each value for the unassigned variable
        for value in self.order_domain_values(unassigned_var, assignment):
            # Check if the assignment is consistent with constraints
            if self.consistent(assignment):
                # Assign the value to the variable
                assignment[unassigned_var] = value

                # Recursively attempt to continue the assignment
                result = self.backtrack(assignment)
                if result is not None:
                    return result

                # If assignment fails, backtrack by removing the value
                del assignment[unassigned_var]

        # If no value works, return None to signal failure
        return None
        
        

def main():
    # Check usage
    if len(sys.argv) not in [3, 4]:
        sys.exit("Usage: python generate.py structure words [output]")

    # Parse command-line arguments
    structure = sys.argv[1]
    words = sys.argv[2]
    output = sys.argv[3] if len(sys.argv) == 4 else None

    # Generate crossword
    crossword = Crossword(structure, words)
    creator = CrosswordCreator(crossword)
    assignment = creator.solve()

    # Print result
    if assignment is None:
        print("No solution.")
    else:
        creator.print(assignment)
        if output:
            creator.save(assignment, output)


if __name__ == "__main__":
    main()
